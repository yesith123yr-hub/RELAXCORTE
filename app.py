
import streamlit as st
import plotly.graph_objects as go
import math

BLOCK_HEIGHT_CM = 120
SUBBLOCK_LENGTH_CM = 190

st.set_page_config(page_title="Corte de Espuma – Persistente (sin kerf)", layout="wide")
st.title("Bloques y Sub-bloques + 3D (SIN kerf, estado persistente)")

# --------------------------- Helpers 3D ---------------------------
def add_box(fig, x0, y0, z0, dx, dy, dz, name="pieza"):
    x = [x0, x0+dx, x0+dx, x0, x0, x0+dx, x0+dx, x0]
    y = [y0, y0, y0+dy, y0+dy, y0, y0, y0+dy, y0+dy]
    z = [z0, z0, z0, z0, z0+dz, z0+dz, z0+dz, z0+dz]
    I = [0,1,2, 0,2,3, 0,1,5, 0,5,4, 1,2,6, 1,6,5, 2,3,7, 2,7,6, 3,0,4, 3,4,7, 4,5,6, 4,6,7]
    J = [1,2,3, 2,3,0, 1,5,4, 5,4,0, 2,6,5, 6,5,1, 3,7,6, 7,6,2, 0,4,7, 4,7,3, 5,6,7, 6,7,4]
    K = [2,3,0, 3,0,1, 5,4,0, 4,0,1, 6,5,1, 5,1,2, 7,6,2, 6,2,3, 4,7,3, 7,3,0, 6,7,4, 7,4,5]
    fig.add_trace(go.Mesh3d(x=x, y=y, z=z, i=I, j=J, k=K, opacity=0.55, name=name, flatshading=True, showscale=False))

def visualize_block_longitudinal(block_len, pattern, altura_cm, show_labels=True):
    fig = go.Figure()
    add_box(fig, 0, 0, 0, block_len, SUBBLOCK_LENGTH_CM, altura_cm, name=f"Bloque {block_len}")
    x_cursor = 0.0
    label_x=[]; label_y=[]; label_z=[]; label_text=[]
    keys = [k for k in pattern.keys() if k.startswith("w") and k!="waste"]
    keys = sorted(keys, key=lambda s: int(s[1:]))
    for key in keys:
        w = int(key[1:])
        c = pattern.get(key, 0)
        for _ in range(c):
            add_box(fig, x_cursor, 0, 0, w, SUBBLOCK_LENGTH_CM, altura_cm, name=f"{w} cm")
            if show_labels:
                cx = x_cursor + w/2.0; cy = SUBBLOCK_LENGTH_CM/2.0; cz = altura_cm + 2
                label_x.append(cx); label_y.append(cy); label_z.append(cz); label_text.append(f"{w} cm")
            x_cursor += w
    if show_labels and label_text:
        fig.add_trace(go.Scatter3d(x=label_x, y=label_y, z=label_z, mode="text",
                                   text=label_text, textposition="middle center", name="medidas"))
    fig.update_layout(scene=dict(
        xaxis_title="Largo (cm)",
        yaxis_title=f"Largo sub-bloque ({SUBBLOCK_LENGTH_CM} cm)",
        zaxis_title="Altura (cm)",
        aspectmode='data'
    ), margin=dict(l=0,r=0,t=30,b=0))
    return fig

def visualize_subblock_lamination_simple(width_cm, altura_lamina_cm):
    altura = BLOCK_HEIGHT_CM
    capas = max(1, int(math.floor(altura / max(1.0, float(altura_lamina_cm)))))
    lamina_alt = altura / capas
    fig = go.Figure()
    add_box(fig, 0, 0, 0, width_cm, SUBBLOCK_LENGTH_CM, altura, name=f"Sub-bloque {width_cm}x{SUBBLOCK_LENGTH_CM}x{altura}")
    z0 = 0.0
    for i in range(capas):
        add_box(fig, 0, 0, z0, width_cm, SUBBLOCK_LENGTH_CM, lamina_alt, name=f"{lamina_alt:.1f} cm")
        z0 += lamina_alt
    fig.update_layout(scene=dict(
        xaxis_title="Ancho (cm)",
        yaxis_title=f"Largo ({SUBBLOCK_LENGTH_CM} cm)",
        zaxis_title="Altura (cm)",
        aspectmode='data'
    ), margin=dict(l=0,r=0,t=30,b=0))
    return fig, capas

def visualize_subblock_lamination_mixed(width_cm, heights_cm, counts):
    altura_total = BLOCK_HEIGHT_CM
    seq = []
    for h, c in zip(heights_cm, counts):
        for _ in range(int(c)):
            if h > 0:
                seq.append(float(h))
    fig = go.Figure()
    add_box(fig, 0, 0, 0, width_cm, SUBBLOCK_LENGTH_CM, altura_total, name=f"Sub-bloque {width_cm}x{SUBBLOCK_LENGTH_CM}x{altura_total}")
    z0 = 0.0
    used_layers = 0
    for h in seq:
        if z0 >= altura_total - 1e-6:
            break
        h_eff = h if z0 + h <= altura_total else (altura_total - z0)
        add_box(fig, 0, 0, z0, width_cm, SUBBLOCK_LENGTH_CM, h_eff, name=f"{h} cm")
        z0 += h_eff
        used_layers += 1
    leftover = max(0.0, altura_total - z0)
    fig.update_layout(scene=dict(
        xaxis_title="Ancho (cm)",
        yaxis_title=f"Largo ({SUBBLOCK_LENGTH_CM} cm)",
        zaxis_title="Altura (cm)",
        aspectmode='data'
    ), margin=dict(l=0,r=0,t=30,b=0))
    return fig, used_layers, leftover

# --------------------------- Core logic ---------------------------
def gen_patterns(block_len, widths, max_pieces=20, max_waste=100):
    widths = sorted(widths)
    patterns = []
    def backtrack(start_idx, current_counts, used_len, pieces):
        if used_len <= block_len and pieces > 0:
            waste = block_len - used_len
            if waste <= max_waste:
                pat = {"used": used_len, "waste": waste}
                for w,c in current_counts.items():
                    if c>0:
                        pat[f"w{w}"] = c
                patterns.append(pat)
        if pieces >= max_pieces:
            return
        for i in range(start_idx, len(widths)):
            w = widths[i]
            add_len = w
            if used_len + add_len <= block_len:
                current_counts[w] = current_counts.get(w,0) + 1
                backtrack(i, current_counts, used_len + add_len, pieces+1)
                if current_counts[w] == 1:
                    del current_counts[w]
                else:
                    current_counts[w] -= 1
    if widths: backtrack(0, {}, 0.0, 0)
    uniq = {}
    for p in patterns:
        key = tuple(sorted((k,v) for k,v in p.items() if k.startswith("w") and k!="waste"))
        if key not in uniq or p["waste"] < uniq[key]["waste"]:
            uniq[key] = p
    pats = list(uniq.values())
    def pieces(p): return sum(v for k,v in p.items() if k.startswith("w") and k!="waste")
    pats.sort(key=lambda p: (p["waste"], -pieces(p)))
    return pats

def plan_min_blocks(patterns, demand_subblocks):
    remaining = demand_subblocks.copy()
    sol = [0]*len(patterns)
    def score(p):
        aportes = 0
        for k,v in p.items():
            if k.startswith("w") and k!="waste":
                w = int(k[1:])
                need = max(0, remaining.get(w,0))
                aportes += min(v, need)
        return aportes/(p.get("waste",0)+1.0)
    safety = 20000
    while any(remaining[w] > 0 for w in remaining) and safety>0:
        safety -= 1
        best_idx=None; best_sc=0
        for i,p in enumerate(patterns):
            sc = score(p)
            if sc > best_sc:
                best_sc = sc; best_idx=i
        if best_idx is None or best_sc == 0:
            break
        sol[best_idx]+=1
        p = patterns[best_idx]
        for k,v in p.items():
            if k.startswith("w") and k!="waste":
                w = int(k[1:])
                remaining[w] = max(0, remaining.get(w,0) - v)
    blocks_used = sum(sol)
    return sol, blocks_used, remaining

def parse_heights(s):
    out=[]
    for tok in s.split(","):
        tok = tok.strip().replace(",",".")
        if not tok: continue
        try:
            v = float(tok)
            if v>0:
                out.append(v)
        except:
            pass
    return sorted(set(out))

def laminas_to_subblocks(demand_laminas):
    subblocks = {w:0 for w in demand_laminas.keys()}
    detail = {w:[] for w in demand_laminas.keys()}
    for w, by_h in demand_laminas.items():
        for h, qty in by_h.items():
            capas = int(math.floor(BLOCK_HEIGHT_CM / max(1.0, float(h))))
            if capas <= 0:
                continue
            sb = int(math.ceil(qty / capas))
            subblocks[w] += sb
            if qty>0:
                detail[w].append(f"{int(qty)} láms {h}cm → {sb} sub-bloques (capas {capas})")
    return subblocks, detail

# --------------------------- Session state init ---------------------------
if "results" not in st.session_state:
    st.session_state["results"] = None
if "alturas_snapshot" not in st.session_state:
    st.session_state["alturas_snapshot"] = []
if "lam_simple_height" not in st.session_state:
    st.session_state["lam_simple_height"] = None

# --------------------------- UI ---------------------------
st.caption("Altura del bloque = 120 cm. Largo del sub-bloque = 190 cm. (Sin kerf)")

st.subheader("Alturas de lámina (puedes poner varias)")
altura_list_str = st.text_input("Alturas (cm), separadas por coma", value="12,15")

alturas = parse_heights(altura_list_str)
st.write(f"Alturas activas: {alturas}")

st.subheader("Demanda de LÁMINAS por ancho y altura")
cA, cB = st.columns(2)

def demand_laminas_section(title, widths, alturas_local):
    st.markdown(f"**{title}**")
    demandas = {w:{} for w in widths}
    for w in widths:
        with st.expander(f"Ancho {w} cm", expanded=(w in (100,120))):
            for h in alturas_local:
                key = f"dem_{title}_{w}_{h}"
                demandas[w][h] = st.number_input(f"Láminas de altura {h} cm (ancho {w})", value=0, step=1, min_value=0, key=key)
    return demandas

dem_lam_500 = demand_laminas_section("Bloque 500 (anchos 100,200)", [100,200], alturas)
dem_lam_560 = demand_laminas_section("Bloque 560 (anchos 100,120,140,160)", [100,120,140,160], alturas)

st.markdown("---")

if st.button("Calcular bloques y congelar resultados"):
    demand_sb_500, detail500 = laminas_to_subblocks(dem_lam_500)
    demand_sb_560, detail560 = laminas_to_subblocks(dem_lam_560)
    total_sb_500 = sum(demand_sb_500.values())
    total_sb_560 = sum(demand_sb_560.values())
    widths500 = [100,200]
    widths560 = [100,120,140,160]
    pats500 = gen_patterns(500, widths500)
    pats560 = gen_patterns(560, widths560)
    sol500, blocks500, rem500 = plan_min_blocks(pats500, demand_sb_500) if total_sb_500>0 else ([0]*len(pats500), 0, demand_sb_500)
    sol560, blocks560, rem560 = plan_min_blocks(pats560, demand_sb_560) if total_sb_560>0 else ([0]*len(pats560), 0, demand_sb_560)

    st.session_state["results"] = {
        "demand_sb_500": demand_sb_500,
        "demand_sb_560": demand_sb_560,
        "detail500": detail500,
        "detail560": detail560,
        "pats500": pats500, "pats560": pats560,
        "sol500": sol500, "sol560": sol560,
        "blocks500": blocks500, "blocks560": blocks560
    }
    st.session_state["alturas_snapshot"] = list(alturas)  # congelar alturas para Laminar SIMPLE
    if st.session_state["lam_simple_height"] is None and len(alturas)>0:
        st.session_state["lam_simple_height"] = alturas[0]

# Mostrar resultados si existen (no se pierden por re-ejecuciones)
res = st.session_state["results"]
if res is None:
    st.info("Carga datos y pulsa **Calcular bloques y congelar resultados**. Luego puedes cambiar alturas en LAMINADO sin perder la selección.")
else:
    blocks500 = res["blocks500"]; blocks560 = res["blocks560"]
    st.subheader("Resultado requerido (congelado)")
    st.markdown(f"### 🔷 Bloques 500 cm necesarios: **{blocks500}**")
    st.markdown(f"### 🔶 Bloques 560 cm necesarios: **{blocks560}**")
    st.markdown(f"### ✅ Bloques totales: **{blocks500 + blocks560}**")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Sub-bloques necesarios (500 cm):**")
        st.write(res["demand_sb_500"])
        for w,rows in res["detail500"].items():
            if rows: st.caption(f"{w} cm → " + " | ".join(rows))
    with c2:
        st.markdown("**Sub-bloques necesarios (560 cm):**")
        st.write(res["demand_sb_560"])
        for w,rows in res["detail560"].items():
            if rows: st.caption(f"{w} cm → " + " | ".join(rows))

    st.markdown("---")
    st.subheader("3D – Longitudinal y Laminar (persistente)")
    tabs = st.tabs(["Bloques 500 cm", "Bloques 560 cm", "Laminar SIMPLE", "Laminar MIXTO"])

    with tabs[0]:
        pats500 = res["pats500"]; sol500 = res["sol500"]
        if sum(res["demand_sb_500"].values()) == 0:
            st.info("No hay demanda de 500 cm.")
        elif sum(sol500) == 0:
            st.warning("Hay demanda de 500 cm, pero no se asignaron bloques. Igual puedes ver patrones.")
            if pats500:
                idx = st.number_input("Patrón 3D (500)", min_value=1, max_value=len(pats500), value=1, step=1)
                fig = visualize_block_longitudinal(500, pats500[idx-1], altura_cm=BLOCK_HEIGHT_CM, show_labels=True)
                st.plotly_chart(fig, use_container_width=True)
        else:
            pat_opts = [f"P500-{i+1:03d} (x{sol500[i]})" for i in range(len(pats500)) if sol500[i] > 0]
            pat_idx_map = [i for i in range(len(pats500)) if sol500[i] > 0]
            sel = st.selectbox("Patrón", options=list(range(len(pat_opts))), format_func=lambda i: pat_opts[i])
            i_pat = pat_idx_map[sel]
            fig = visualize_block_longitudinal(500, pats500[i_pat], altura_cm=BLOCK_HEIGHT_CM, show_labels=True)
            st.plotly_chart(fig, use_container_width=True)

    with tabs[1]:
        pats560 = res["pats560"]; sol560 = res["sol560"]
        if sum(res["demand_sb_560"].values()) == 0:
            st.info("No hay demanda de 560 cm.")
        elif sum(sol560) == 0:
            st.warning("Hay demanda de 560 cm, pero no se asignaron bloques. Igual puedes ver patrones.")
            if pats560:
                idx = st.number_input("Patrón 3D (560)", min_value=1, max_value=len(pats560), value=1, step=1, key="idx560")
                fig = visualize_block_longitudinal(560, pats560[idx-1], altura_cm=BLOCK_HEIGHT_CM, show_labels=True)
                st.plotly_chart(fig, use_container_width=True)
        else:
            pat_opts = [f"P560-{i+1:03d} (x{sol560[i]})" for i in range(len(pats560)) if sol560[i] > 0]
            pat_idx_map = [i for i in range(len(pats560)) if sol560[i] > 0]
            sel = st.selectbox("Patrón", options=list(range(len(pat_opts))), format_func=lambda i: pat_opts[i], key="p560")
            i_pat = pat_idx_map[sel]
            fig = visualize_block_longitudinal(560, pats560[i_pat], altura_cm=BLOCK_HEIGHT_CM, show_labels=True)
            st.plotly_chart(fig, use_container_width=True)

    with tabs[2]:
        st.markdown("**Laminar SIMPLE** (selección persistente)")
        alturas_snap = st.session_state["alturas_snapshot"]
        if not alturas_snap:
            st.info("Primero calcula para congelar alturas.")
        else:
            # Mantener selección previa aunque el script se reejecute
            default_h = st.session_state.get("lam_simple_height", alturas_snap[0])
            # selectbox con key fijo = mantiene elección
            h_sel = st.selectbox("Altura de lámina", options=alturas_snap, index=alturas_snap.index(default_h) if default_h in alturas_snap else 0, key="lam_simple_sel")
            # actualizar en session_state la selección actual
            st.session_state["lam_simple_height"] = h_sel
            ancho_sb = st.selectbox("Ancho del sub-bloque", options=[100,120,140,160,200], index=0, key="lsb")
            fig_lam, capas = visualize_subblock_lamination_simple(ancho_sb, h_sel)
            st.plotly_chart(fig_lam, use_container_width=True)
            st.caption(f"Con altura {h_sel} cm → {capas} láminas por sub-bloque (sobre 120 cm).")

    with tabs[3]:
        st.markdown("**Laminar MIXTO** (varias alturas en el MISMO sub-bloque, secuencia)")
        c1, c2, c3 = st.columns([2,1,1])
        with c1:
            alturas_mix = st.text_input("Secuencia de alturas (cm), separadas por coma (ej: 3,7,3,7)", value="3,7,3,7")
        with c2:
            repeticiones = st.text_input("Repeticiones por cada altura (misma cantidad de números, ej: 5,5,5,5)", value="5,5,5,5")
        with c3:
            ancho_mix = st.selectbox("Ancho sub-bloque", options=[100,120,140,160,200], index=0, key="amix")
        try:
            h_list = [float(x.strip().replace(",", ".")) for x in alturas_mix.split(",") if x.strip()]
            rep_list = [int(x.strip()) for x in repeticiones.split(",") if x.strip()]
            if len(rep_list) < len(h_list):
                rep_list += [1]*(len(h_list)-len(rep_list))
            elif len(rep_list) > len(h_list):
                rep_list = rep_list[:len(h_list)]
            fig_mix, used_layers, leftover = visualize_subblock_lamination_mixed(ancho_mix, h_list, rep_list)
            st.plotly_chart(fig_mix, use_container_width=True)
            if leftover > 0.01:
                st.caption(f"Queda un remanente sin laminar de {leftover:.1f} cm (sobre 120 cm).")
            else:
                st.caption("Bloque laminar completo hasta 120 cm.")
        except Exception as e:
            st.error(f"Revisa los valores. Detalle: {e}")
