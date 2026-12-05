"""UV-Vis Spectroscopy Explorer - Streamlit app (module 1 of a spectroscopy learning platform)."""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
import streamlit.components.v1 as components

from animations import INSTRUMENT_HTML, PRINCIPLE_HTML

try:
    from rdkit import Chem
    from rdkit.Chem import Descriptors, Draw, rdMolDescriptors
    RDKIT_OK = True
except Exception:  # RDKit not installed
    RDKIT_OK = False

st.set_page_config(page_title="UV-Vis Explorer", page_icon="🌈", layout="wide")


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def gaussian(x, mu, fwhm):
    sigma = fwhm / 2.3548
    return np.exp(-((x - mu) ** 2) / (2 * sigma ** 2))


def smoothstep(t):
    return t * t * (3 - 2 * t)


DATA_DIR = Path(__file__).parent / "data"
LIT_COLS = ["drug", "synonyms", "lambda_max_nm", "eps", "a1_1", "medium", "drug_class", "source", "verified"]


@st.cache_data
def load_literature():
    try:
        return pd.read_csv(DATA_DIR / "uv_literature.csv", dtype=str).fillna("")
    except Exception:
        return pd.DataFrame(columns=LIT_COLS)


@st.cache_data
def load_fg():
    try:
        return pd.read_csv(DATA_DIR / "functional_groups.csv")
    except Exception:
        return pd.DataFrame(columns=["group", "example", "transition", "lambda_min_nm", "lambda_max_nm",
                                     "eps_min", "eps_max", "notes"])


def get_lit():
    """Base literature table + any rows the user uploaded this session."""
    base = load_literature()
    extra = st.session_state.get("lit_extra")
    if extra is not None and not extra.empty:
        return pd.concat([base, extra], ignore_index=True)
    return base


def lit_values(cell):
    out = []
    for v in str(cell).replace(",", ";").split(";"):
        try:
            out.append(float(v.strip()))
        except ValueError:
            pass
    return out


def lit_lookup(name):
    n = name.strip().lower()
    df = get_lit()
    if not n or df.empty:
        return df.iloc[0:0]
    keep = []
    for _, r in df.iterrows():
        names = [r["drug"].lower()] + [s.strip().lower() for s in str(r["synonyms"]).split(";") if s.strip()]
        keep.append(n in names)
    return df[keep]


# ----------------------------------------------------------------------------
# Page header + sidebar
# ----------------------------------------------------------------------------
st.title("🌈 UV-Vis Spectroscopy Explorer")
st.caption("Learn how UV-Visible spectroscopy works, then explore any compound you type in.")

with st.sidebar:
    st.header("About")
    st.write("Module 1 of an open spectroscopy learning platform. IR, NMR and MS modules come next.")
    st.warning(
        "Predicted spectra are rule-based **teaching estimates** (typically ±20-40 nm), "
        "not a substitute for measured data."
    )

tabs = st.tabs([
    "1 · Principle",
    "2 · Electron animation",
    "3 · Beer–Lambert lab",
    "4 · Conjugation & λmax",
    "5 · Explore a compound",
    "6 · Quiz",
    "7 · Literature & groups",
])

# ----------------------------------------------------------------------------
# TAB 1 - Principle
# ----------------------------------------------------------------------------
with tabs[0]:
    st.header("How UV-Vis spectroscopy works")
    anim = st.tabs(["🎬 Animated principle", "🎬 Animated instrument"])
    with anim[0]:
        st.caption("A photon is absorbed only when its energy equals the orbital gap. Drag the sliders and watch.")
        components.html(PRINCIPLE_HTML, height=640, scrolling=True)
    with anim[1]:
        st.caption("Follow the light through the spectrophotometer while the spectrum is recorded live.")
        components.html(INSTRUMENT_HTML, height=820, scrolling=True)
    st.divider()
    st.subheader("📖 Notes")
    left, right = st.columns([1.2, 1])
    with left:
        st.markdown(
            """
**1. Light carries energy.** UV (200–400 nm) and visible (400–700 nm) photons have energies of roughly 1.8–6 eV,
the same size as the gap between a molecule's electronic orbitals.
"""
        )
        st.latex(r"E = h\nu = \frac{hc}{\lambda}")
        st.markdown(
            """
**2. Resonant absorption.** A molecule absorbs a photon only if the photon energy equals the gap between an
occupied orbital (e.g. HOMO) and an empty one (e.g. LUMO). Other wavelengths pass straight through.

**3. Transitions you will meet**
- **σ → σ\\*** : very high energy (< 200 nm), e.g. alkanes. Not seen on standard instruments.
- **n → σ\\*** : 150–250 nm, e.g. alcohols, amines, halides.
- **π → π\\*** : 170–250 nm for isolated C=C; moves to longer wavelength with conjugation. Strong (ε 10³–10⁵).
- **n → π\\*** : 270–350 nm, e.g. C=O. Symmetry-forbidden, so weak (ε 10–100).

**4. Beer–Lambert law** links absorbance to concentration:
"""
        )
        st.latex(r"A = \log_{10}\frac{I_0}{I} = \varepsilon\, b\, c \qquad \%T = 10^{-A}\times 100")
        st.markdown(
            """
ε = molar absorptivity (L·mol⁻¹·cm⁻¹), b = path length (cm), c = concentration (mol/L).

**5. Vocabulary**
- **Chromophore:** group responsible for absorption (C=O, C=C–C=C, aromatic ring, N=N…).
- **Auxochrome:** group (–OH, –NH₂, –OR) that shifts/intensifies a chromophore's band.
- **Bathochromic (red) shift:** λmax moves to longer wavelength. **Hypsochromic (blue) shift:** shorter.
- **Hyperchromic / hypochromic:** ε increases / decreases.

**6. Where Beer's law fails:** high concentration (> ~10 mM), absorbance above ~1.5, stray light,
chemical equilibria (e.g. dimerisation, pH effects), fluorescence, wide slit widths.
"""
        )
    with right:
        st.subheader("Inside the spectrophotometer")
        st.graphviz_chart(
            """
digraph G {
  rankdir=TB; bgcolor="transparent";
  node [shape=box, style="rounded,filled", fillcolor="#e8f0fe", fontname="Helvetica", color="#4a6fa5"];
  edge [color="#4a6fa5"];
  Source [label="Light source\\nD2 lamp (UV) + tungsten/halogen (Vis)"];
  Mono   [label="Monochromator\\n(entrance slit → grating → exit slit)"];
  Sample [label="Sample cuvette\\n(quartz for UV, b = 1 cm)"];
  Det    [label="Detector\\n(photomultiplier / photodiode)"];
  Out    [label="Computer\\nA vs λ spectrum"];
  Source -> Mono -> Sample -> Det -> Out;
}
"""
        )
        st.subheader("Solvent UV cut-offs")
        st.dataframe(
            pd.DataFrame({
                "Solvent": ["Water", "Acetonitrile", "Hexane", "Methanol", "Ethanol", "Dichloromethane",
                            "Chloroform", "Acetone"],
                "Cut-off (nm)": [190, 190, 195, 205, 210, 233, 245, 330],
            }),
            hide_index=True,
            width="stretch",
        )
        st.caption("Choose a solvent whose cut-off is at least ~20 nm below the band you want to measure. "
                   "Use quartz cuvettes below ~320 nm (glass and plastic absorb).")

# ----------------------------------------------------------------------------
# TAB 2 - Electron animation
# ----------------------------------------------------------------------------
LEVELS = {"σ": 0.0, "π": 3.0, "n": 4.3, "π*": 7.0, "σ*": 9.8}
TRANSITIONS = {
    "π → π*": ("π", "π*", "170–250 nm isolated; longer with conjugation", "10³–10⁵", "Allowed - strong"),
    "n → π*": ("n", "π*", "270–350 nm", "10–100", "Symmetry-forbidden - weak"),
    "n → σ*": ("n", "σ*", "150–250 nm", "100–3000", "Allowed - medium, far UV"),
    "σ → σ*": ("σ", "σ*", "< 200 nm", "-", "Allowed - vacuum UV only"),
}


def make_animation(low, up, absorbed):
    y0, y1 = LEVELS[low], LEVELS[up]
    d_e = y1 - y0
    freq = (d_e if absorbed else d_e * 0.45) / 2.0
    ex = 0.75
    end_c = 0.35 if absorbed else 3.2
    centers = np.linspace(-4.0, end_c, 26)

    def photon(c):
        x = np.linspace(c - 1.0, c + 1.0, 100)
        y = y0 + 0.35 * np.sin(2 * np.pi * freq * (x - c))
        return x, y

    # static (never animated) electrons in filled orbitals
    sx, sy = [], []
    for name in ["σ", "π", "n"]:
        if name == low:
            sx.append(0.3)
            sy.append(LEVELS[name])
        else:
            sx += [0.3, 0.75]
            sy += [LEVELS[name]] * 2

    px, py = photon(centers[0])
    fig = go.Figure(
        data=[
            go.Scatter(x=px, y=py, mode="lines", line=dict(color="#e8a100", width=3), name="photon"),
            go.Scatter(x=[ex], y=[y0], mode="markers", marker=dict(size=15, color="#1f77b4"), name="electron"),
            go.Scatter(x=sx, y=sy, mode="markers", marker=dict(size=15, color="#1f77b4"), showlegend=False),
        ]
    )

    frames = []
    for i, c in enumerate(centers):
        x, y = photon(c)
        frames.append(go.Frame(
            data=[go.Scatter(x=x, y=y), go.Scatter(x=[ex], y=[y0])],
            traces=[0, 1], name=f"p{i}"))
    if absorbed:
        n_up = 14
        for i in range(n_up):
            t = smoothstep((i + 1) / n_up)
            frames.append(go.Frame(
                data=[go.Scatter(x=[], y=[]), go.Scatter(x=[ex], y=[y0 + d_e * t])],
                traces=[0, 1], name=f"e{i}"))
    fig.frames = frames

    for name, y in LEVELS.items():
        active = name in (low, up)
        fig.add_shape(type="line", x0=-0.1, x1=1.05, y0=y, y1=y,
                      line=dict(color="#d62728" if active else "#999999", width=5 if active else 2))
        fig.add_annotation(x=1.15, y=y, text=f"<b>{name}</b>", showarrow=False, xanchor="left", font=dict(size=15))
    fig.add_annotation(x=1.8, y=y1, ax=1.8, ay=y0, xref="x", yref="y", axref="x", ayref="y",
                       showarrow=True, arrowhead=2, arrowwidth=2, text="")
    fig.add_annotation(x=1.95, y=(y0 + y1) / 2, text="ΔE = hc/λ", showarrow=False, xanchor="left")

    fig.update_layout(
        height=460, margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(range=[-4.6, 3.8], visible=False),
        yaxis=dict(range=[-1.5, 11.2], title="Orbital energy →", showticklabels=False),
        legend=dict(orientation="h", y=-0.05),
        updatemenus=[dict(
            type="buttons", x=0.02, y=1.0, xanchor="left", yanchor="top",
            buttons=[
                dict(label="▶ Play", method="animate",
                     args=[None, {"frame": {"duration": 60, "redraw": True},
                                  "fromcurrent": True, "transition": {"duration": 0}}]),
                dict(label="⏸ Pause", method="animate",
                     args=[[None], {"frame": {"duration": 0, "redraw": False},
                                    "mode": "immediate", "transition": {"duration": 0}}]),
            ])],
    )
    return fig


with tabs[1]:
    st.header("Watch a photon excite an electron")
    c1, c2 = st.columns([1, 2])
    with c1:
        trans = st.selectbox("Electronic transition", list(TRANSITIONS.keys()))
        absorbed = st.radio("Photon energy", ["Matches the gap (absorbed)", "Too low (passes through)"]) \
            .startswith("Matches")
        low, up, region, eps_rng, rule = TRANSITIONS[trans]
        st.markdown(f"**Typical region:** {region}  \n**Typical ε:** {eps_rng}  \n**Selection rule:** {rule}")
        st.info("Press ▶ Play on the chart. Only a photon whose energy equals ΔE is absorbed; "
                "its wavelength is shorter (wave drawn tighter) because higher energy = shorter λ.")
    with c2:
        st.plotly_chart(make_animation(low, up, absorbed), width="stretch")

# ----------------------------------------------------------------------------
# TAB 3 - Beer-Lambert lab
# ----------------------------------------------------------------------------
with tabs[2]:
    st.header("Beer–Lambert law lab")
    c1, c2 = st.columns([1, 2])
    with c1:
        eps = st.number_input("ε at λmax (L·mol⁻¹·cm⁻¹)", 1.0, 300000.0, 15000.0, step=500.0)
        b = st.selectbox("Path length b (cm)", [0.1, 0.2, 0.5, 1.0, 2.0, 5.0], index=3)
        conc_uM = st.slider("Concentration (µM)", 0.1, 200.0, 30.0)
        lam_max = st.slider("λmax (nm)", 200, 700, 280)
        fwhm = st.slider("Band width, FWHM (nm)", 10, 100, 40)
    a_max = eps * b * conc_uM * 1e-6
    with c2:
        m1, m2, m3 = st.columns(3)
        m1.metric("Absorbance at λmax", f"{a_max:.3f}")
        m2.metric("% Transmittance", f"{10 ** (-a_max) * 100:.1f} %")
        m3.metric("I / I₀", f"{10 ** (-a_max):.3f}")
        if a_max > 1.5:
            st.warning("A > 1.5: very little light reaches the detector. Dilute the sample or use a shorter path.")
        elif a_max < 0.05:
            st.info("A < 0.05: signal is close to noise. Concentrate the sample or use a longer path.")
        else:
            st.success("Absorbance is in the reliable window (≈ 0.1-1.0).")
        wl = np.arange(200, 801)
        fig = go.Figure(go.Scatter(x=wl, y=a_max * gaussian(wl, lam_max, fwhm), mode="lines",
                                   line=dict(width=3)))
        fig.update_layout(xaxis_title="Wavelength (nm)", yaxis_title="Absorbance (A)", height=330,
                          margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig, width="stretch")

    st.subheader("Calibration curve & real-world deviations")
    d1, d2 = st.columns([1, 2])
    with d1:
        top = st.slider("Highest standard (µM)", 20.0, 500.0, 150.0)
        stray = st.slider("Stray light (%)", 0.0, 5.0, 0.0, 0.1)
        noise = st.slider("Noise (± A)", 0.0, 0.02, 0.003, 0.001)
    cs = np.linspace(0, top, 8)
    a_true = eps * b * cs * 1e-6
    s = stray / 100
    a_obs = -np.log10((10 ** (-a_true) + s) / (1 + s)) + np.random.default_rng(42).normal(0, noise, cs.size)
    slope, intercept = np.polyfit(cs, a_obs, 1)
    pred = slope * cs + intercept
    r2 = 1 - np.sum((a_obs - pred) ** 2) / np.sum((a_obs - a_obs.mean()) ** 2)
    with d2:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=cs, y=a_true, mode="lines", line=dict(dash="dot"), name="Ideal Beer's law"))
        fig2.add_trace(go.Scatter(x=cs, y=a_obs, mode="markers", marker=dict(size=10), name="Measured standards"))
        fig2.add_trace(go.Scatter(x=cs, y=pred, mode="lines", name=f"Linear fit (R² = {r2:.4f})"))
        fig2.update_layout(xaxis_title="Concentration (µM)", yaxis_title="Absorbance", height=330,
                           margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25))
        st.plotly_chart(fig2, width="stretch")
    u1, u2 = st.columns(2)
    a_unk = u1.number_input("Measured absorbance of your unknown", 0.0, 3.0, 0.40, 0.01)
    if slope > 0:
        c_unk = (a_unk - intercept) / slope
        u2.metric("Unknown concentration", f"{c_unk:.1f} µM")
        if c_unk > top or c_unk < 0:
            u2.warning("Outside the calibration range - extrapolation is unreliable.")
    st.caption("Try raising stray light: the curve bends over at high absorbance - this is why A > 1.5 is unreliable.")

# ----------------------------------------------------------------------------
# TAB 4 - Conjugation & Woodward-Fieser
# ----------------------------------------------------------------------------
with tabs[3]:
    st.header("Conjugation shifts λmax to longer wavelength")
    beta = st.slider("Hückel resonance integral |β| (eV)", 2.0, 6.0, 4.6, 0.1)
    ks = np.arange(1, 8)
    n_c = 2 * ks
    gap = 4 * beta * np.sin(np.pi / (2 * (n_c + 1)))
    lam_model = 1239.84 / gap
    exp_vals = {1: 165, 2: 217, 3: 258, 4: 290, 5: 334, 6: 364}
    fig3 = go.Figure()
    fig3.add_trace(go.Scatter(x=ks, y=lam_model, mode="lines+markers", name="Simple Hückel model"))
    fig3.add_trace(go.Scatter(x=list(exp_vals), y=list(exp_vals.values()), mode="lines+markers",
                              name="Experimental λmax (approx.)"))
    fig3.add_hline(y=400, line_dash="dot", annotation_text="Visible region starts (colour appears)")
    fig3.update_layout(xaxis_title="Number of conjugated C=C bonds in linear polyene",
                       yaxis_title="λmax (nm)", height=360, margin=dict(l=10, r=10, t=10, b=10),
                       legend=dict(orientation="h", y=-0.25))
    st.plotly_chart(fig3, width="stretch")
    st.caption("More conjugation → smaller HOMO-LUMO gap → longer λmax. The simple model captures the trend but "
               "overestimates for long chains; β-carotene (11 C=C) absorbs near 450 nm, which is why it looks orange.")

    st.subheader("Woodward–Fieser calculator")
    wf1, wf2 = st.tabs(["Conjugated dienes", "α,β-Unsaturated carbonyls"])

    with wf1:
        bases = {"Acyclic diene (217)": 217, "Heteroannular / transoid diene (214)": 214,
                 "Homoannular / cisoid diene (253)": 253}
        base_name = st.selectbox("Parent chromophore", list(bases.keys()), key="dbase")
        d_inc = {"Additional conjugated C=C (+30)": 30, "Exocyclic C=C (+5)": 5,
                 "Alkyl substituent / ring residue (+5)": 5, "–OAc / –OCOR (+0)": 0, "–OR (+6)": 6,
                 "–SR (+30)": 30, "–Cl or –Br (+5)": 5, "–NR₂ (+60)": 60}
        total = bases[base_name]
        cols = st.columns(4)
        for i, (lbl, val) in enumerate(d_inc.items()):
            n = cols[i % 4].number_input(lbl, 0, 10, 0, key=f"d{i}")
            total += n * val
        st.metric("Calculated λmax", f"{total} nm")

    with wf2:
        ebases = {"Acyclic or six-ring enone (215)": 215, "Five-ring enone (202)": 202, "Enal / aldehyde (207)": 207,
                  "α,β-Unsaturated acid or ester (195)": 195}
        ebase_name = st.selectbox("Parent chromophore", list(ebases.keys()), key="ebase")
        e_inc = {"Extended conjugation, per C=C (+30)": 30, "Homoannular diene (+39)": 39, "Exocyclic C=C (+5)": 5,
                 "α-alkyl/ring residue (+10)": 10, "β-alkyl/ring residue (+12)": 12, "γ or higher alkyl (+18)": 18,
                 "α-OH (+35)": 35, "β-OH (+30)": 30, "δ-OH (+50)": 50, "α-OMe (+35)": 35, "β-OMe (+30)": 30,
                 "β-NR₂ (+95)": 95, "α-Cl (+15)": 15, "β-Cl (+12)": 12, "α-Br (+25)": 25, "β-Br (+30)": 30}
        solvents = {"Methanol / ethanol (0)": 0, "Chloroform (+1)": 1, "Dioxane (+5)": 5, "Diethyl ether (+7)": 7,
                    "Hexane / cyclohexane (+11)": 11, "Water (-8)": -8}
        sol_name = st.selectbox("Solvent correction", list(solvents.keys()))
        total2 = ebases[ebase_name] + solvents[sol_name]
        cols = st.columns(4)
        for i, (lbl, val) in enumerate(e_inc.items()):
            n = cols[i % 4].number_input(lbl, 0, 10, 0, key=f"e{i}")
            total2 += n * val
        st.metric("Calculated λmax (π→π*)", f"{total2} nm")
    st.caption("Woodward–Fieser rules are empirical and typically accurate to ±5–10 nm for simple systems.")

# ----------------------------------------------------------------------------
# TAB 5 - Explore a compound
# ----------------------------------------------------------------------------
# key, name, SMARTS, [(transition, lambda_nm, epsilon)], typical range text, note
CHROMOPHORES = [
    dict(key="polyene", name="Conjugated diene / polyene", smarts="[CX3]=[CX3]-[CX3]=[CX3]",
         bands=[("π→π*", 217, 15000)], rng="215–260 nm (+~30 nm per extra C=C)",
         note="Estimated as 217 + 30 × (conjugated C=C − 2); alkyl groups add ~5 nm each."),
    dict(key="enone", name="α,β-Unsaturated carbonyl", smarts="[CX3]=[CX3]-[CX3]=[OX1]",
         bands=[("π→π*", 230, 12000), ("n→π*", 320, 50)], rng="π→π* 215–250; n→π* 310–330",
         note="Use the Woodward–Fieser tab for a better π→π* estimate."),
    dict(key="aryl_carbonyl", name="Aryl carbonyl (ketone / aldehyde / acid)", smarts="c-[CX3]=[OX1]",
         bands=[("π→π*", 245, 13000), ("π→π* (benzenoid)", 280, 1100), ("n→π*", 320, 60)],
         rng="240–250, 270–290, 310–330", note="Carbonyl conjugated with an aromatic ring."),
    dict(key="ketone", name="Ketone C=O", smarts="[#6][CX3](=[OX1])[#6]",
         bands=[("n→π*", 280, 20)], rng="270–300 nm, ε 10–30", note="Weak, forbidden transition."),
    dict(key="aldehyde", name="Aldehyde C=O", smarts="[CX3H1](=[OX1])[#6]",
         bands=[("n→π*", 290, 15)], rng="280–300 nm, ε 10–20", note="Weak, forbidden transition."),
    dict(key="carboxyl", name="Carboxyl / ester / amide C=O", smarts="[CX3](=[OX1])[OX2,NX3]",
         bands=[("n→π*", 210, 60)], rng="205–215 nm, ε 50–100", note="Close to the solvent cut-off."),
    dict(key="benzene", name="Benzene ring", smarts="c1ccccc1",
         bands=[("π→π* (E2)", 204, 7900), ("π→π* (B band)", 255, 200)], rng="204 and ~255 nm",
         note="B band shows vibrational fine structure in non-polar solvents."),
    dict(key="auxo", name="Aromatic ring + auxochrome (–OH, –OR, –NR₂)",
         smarts="[$(c[OX2;+0]),$(c[NX3;+0;!$(NC=O)])]",
         bands=[("π→π* (shifted E2)", 230, 7000), ("π→π* (shifted B)", 278, 1500)],
         rng="~230 and 270–290 nm", note="Lone pair donation red-shifts and intensifies benzene bands."),
    dict(key="nitro_arom", name="Aromatic nitro", smarts="c[N+](=O)[O-]",
         bands=[("π→π* (charge transfer)", 260, 8000), ("n→π*", 340, 125)], rng="250–270 and ~330–340 nm",
         note="Strong electron-withdrawing chromophore."),
    dict(key="nitro_aliph", name="Aliphatic nitro", smarts="[CX4][N+](=O)[O-]",
         bands=[("n→π*", 275, 15)], rng="270–280 nm, ε ~10–20", note="Weak."),
    dict(key="azo_aryl", name="Aryl azo (–N=N–)", smarts="c[NX2]=[NX2]c",
         bands=[("π→π*", 320, 20000), ("n→π*", 440, 400)], rng="~320 nm (strong), ~440 nm (weak)",
         note="Azo dyes are coloured because of the visible n→π* / extended π→π* bands."),
    dict(key="naphthalene", name="Naphthalene-type fused ring", smarts="c1ccc2ccccc2c1",
         bands=[("π→π*", 221, 100000), ("π→π*", 275, 5600), ("π→π*", 312, 250)],
         rng="~220, 275, 312 nm", note="More fused rings → further red shift."),
    dict(key="anthracene", name="Anthracene-type fused ring", smarts="c1ccc2cc3ccccc3cc2c1",
         bands=[("π→π*", 252, 200000), ("π→π*", 356, 8000)], rng="~250 and 340–380 nm",
         note="Extended linear fusion pushes absorption toward the visible."),
    dict(key="hetarom", name="Heteroaromatic ring (N/O/S)", smarts="[a;!#6]",
         bands=[("π→π*", 260, 6000)], rng="240–280 nm", note="e.g. pyridine ~251, caffeine ~273 nm."),
    dict(key="alkene", name="Isolated C=C", smarts="[CX3]=[CX3]",
         bands=[("π→π*", 175, 10000)], rng="170–190 nm (far UV)",
         note="Not observable on standard instruments (< 190 nm)."),
]
SUPPRESS = {
    "ketone": ["enone", "aryl_carbonyl"], "aldehyde": ["enone", "aryl_carbonyl"],
    "benzene": ["naphthalene", "anthracene"], "naphthalene": ["anthracene"],
    "nitro_aliph": ["nitro_arom"], "alkene": ["polyene", "enone"],
}
EXAMPLES = ["—", "benzene", "acetone", "toluene", "aniline", "phenol", "acetophenone", "nitrobenzene",
            "1,3-butadiene", "caffeine", "paracetamol", "aspirin", "azobenzene", "naphthalene", "beta-carotene"]


@st.cache_data(show_spinner=False, ttl=600)
def pubchem_lookup(name):
    base = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/" + requests.utils.quote(name, safe="")
    for prop in ("SMILES", "IsomericSMILES", "CanonicalSMILES"):
        try:
            r = requests.get(f"{base}/property/{prop},MolecularFormula,MolecularWeight,IUPACName/JSON", timeout=15)
        except requests.RequestException as exc:
            return {"error": f"Network error: {exc}"}
        if r.status_code == 200:
            props = r.json()["PropertyTable"]["Properties"][0]
            smi = next((v for k, v in props.items() if "SMILES" in k.upper()), None)
            return {"smiles": smi, "iupac": props.get("IUPACName"), "cid": props.get("CID")}
        if r.status_code == 404:
            return {"error": "Compound not found in PubChem. Check the spelling or paste a SMILES string."}
    return {"error": "PubChem lookup failed."}


def conjugated_info(mol):
    """Return (atoms in largest conjugated system, number of non-aromatic C=C in it)."""
    parent = list(range(mol.GetNumAtoms()))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    conj_bonds = [bd for bd in mol.GetBonds() if bd.GetIsConjugated()]
    for bd in conj_bonds:
        a, c = find(bd.GetBeginAtomIdx()), find(bd.GetEndAtomIdx())
        if a != c:
            parent[a] = c
    comps = {}
    for bd in conj_bonds:
        comps.setdefault(find(bd.GetBeginAtomIdx()), set()).update([bd.GetBeginAtomIdx(), bd.GetEndAtomIdx()])
    if not comps:
        return 0, 0
    atoms = max(comps.values(), key=len)
    k = 0
    for bd in mol.GetBonds():
        if (bd.GetBondType() == Chem.BondType.DOUBLE and not bd.GetIsAromatic()
                and bd.GetBeginAtomIdx() in atoms and bd.GetEndAtomIdx() in atoms
                and bd.GetBeginAtom().GetSymbol() == "C" and bd.GetEndAtom().GetSymbol() == "C"):
            k += 1
    return len(atoms), k


def analyse(mol):
    found = {}
    for ch in CHROMOPHORES:
        patt = Chem.MolFromSmarts(ch["smarts"])
        if patt is not None and mol.HasSubstructMatch(patt):
            found[ch["key"]] = ch
    for key, blockers in SUPPRESS.items():
        if key in found and any(bk in found for bk in blockers):
            del found[key]
    return found


def explore_tab():
    st.header("Study any compound")
    if not RDKIT_OK:
        st.error("RDKit is not installed. Add `rdkit` to requirements.txt and redeploy.")
        return
    c1, c2, c3 = st.columns([1.2, 1, 1])
    mode = c1.radio("Input type", ["Compound name (PubChem)", "SMILES"], horizontal=True)
    example = c2.selectbox("…or pick an example", EXAMPLES)
    default = "caffeine" if mode.startswith("Compound") else "Cn1cnc2c1c(=O)n(C)c(=O)n2C"
    query = c1.text_input("Enter name or SMILES", default)
    if example != "—":
        query, mode = example, "Compound name (PubChem)"
    p1, p2 = st.columns(2)
    conc = p1.number_input("Concentration (µM)", 0.1, 100000.0, 50.0, key="exp_conc")
    path = p2.selectbox("Path length (cm)", [0.1, 0.2, 0.5, 1.0, 2.0, 5.0], index=3, key="exp_path")

    smiles, title = query.strip(), query.strip()
    if mode.startswith("Compound"):
        with st.spinner("Searching PubChem…"):
            res = pubchem_lookup(query.strip())
        if "error" in res:
            st.error(res["error"])
            return
        smiles, title = res["smiles"], res.get("iupac") or query
    mol = Chem.MolFromSmiles(smiles) if smiles else None
    if mol is None:
        st.error("Could not parse that structure. Check the SMILES string.")
        return

    lit = lit_lookup(query)
    left, right = st.columns([1, 2])
    with left:
        st.image(Draw.MolToImage(mol, size=(360, 300)), caption=title)
        st.write(f"**Formula:** {rdMolDescriptors.CalcMolFormula(mol)}  \n**MW:** {Descriptors.MolWt(mol):.2f} g/mol")
        n_atoms, k = conjugated_info(mol)
        st.write(f"**Largest conjugated system:** {n_atoms} atoms ({k} non-aromatic C=C)")
        st.caption(f"SMILES: {smiles}")

    found = analyse(mol)
    rows = []
    for ch in found.values():
        for trans, lam, eps in ch["bands"]:
            if ch["key"] == "polyene" and k > 2:
                lam = min(217 + 30 * (k - 2), 700)
            rows.append(dict(Chromophore=ch["name"], Transition=trans, **{"λmax (nm)": lam, "ε (L/mol/cm)": eps,
                             "Typical range": ch["rng"]}))
    df = pd.DataFrame(rows)

    with right:
        if df.empty:
            st.warning("No UV-Vis chromophore recognised above 190 nm. This compound is expected to be essentially "
                       "transparent in the UV-Vis window (σ→σ* and n→σ* transitions lie in the far UV). "
                       "UV-Vis is not a good technique for this molecule; consider IR, NMR or MS.")
        else:
            wl = np.arange(190, 801, 1.0)
            a_pred = np.zeros_like(wl)
            for _, r in df.iterrows():
                if r["λmax (nm)"] >= 190:
                    a_pred += r["ε (L/mol/cm)"] * gaussian(wl, r["λmax (nm)"], 40 if r["ε (L/mol/cm)"] >= 1000 else 30) \
                        * path * conc * 1e-6
            fig = go.Figure(go.Scatter(x=wl, y=a_pred, mode="lines", line=dict(width=3), name="Predicted"))
            for cell in lit["lambda_max_nm"]:
                for v in lit_values(cell):
                    fig.add_vline(x=v, line_dash="dot", line_color="#d62728")
            if not lit.empty:
                fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name="Literature λmax",
                                         line=dict(color="#d62728", dash="dot")))
            up = st.file_uploader("Overlay your experimental spectrum (CSV: wavelength_nm, absorbance)",
                                  type=["csv", "txt"])
            if up is not None:
                try:
                    exp = pd.read_csv(up, header=None).apply(pd.to_numeric, errors="coerce").dropna()
                    fig.add_trace(go.Scatter(x=exp.iloc[:, 0], y=exp.iloc[:, 1], mode="lines", name="Experimental",
                                             line=dict(dash="dash")))
                except Exception:
                    st.error("Could not read that file. Use two numeric columns: wavelength, absorbance.")
            fig.update_layout(xaxis_title="Wavelength (nm)", yaxis_title="Absorbance (predicted)", height=360,
                              margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25))
            st.plotly_chart(fig, width="stretch")
            peak = a_pred.max()
            if peak < 0.05:
                st.info("Predicted absorbance is very low at this concentration - increase concentration "
                        "(weak n→π* bands need mM solutions).")

    if not df.empty:
        df["Conc. for A = 0.7 (µM)"] = (0.7 / (df["ε (L/mol/cm)"] * path) * 1e6).round(1)
        df["Observable?"] = np.where(df["λmax (nm)"] >= 200, "Yes", "Far UV - no")
        st.subheader("Detected chromophores and expected bands")
        st.dataframe(df, hide_index=True, width="stretch")
        longest = df["λmax (nm)"].max()
        if longest > 400:
            st.success(f"A band near {longest:.0f} nm lies in the visible region: the compound is likely coloured.")
        st.caption("Notes: " + " · ".join(sorted({ch["note"] for ch in found.values()})))
        st.caption("Practical tip: choose a solvent with a UV cut-off ≥ 20 nm below your λmax, and tune the "
                   "concentration so that A falls between 0.1 and 1.0.")


    if not lit.empty:
        st.subheader("📚 Literature λmax")
        show = lit.copy()
        show["Status"] = np.where(show["verified"].str.upper() == "Y", "✅ verified", "⚠ unverified seed")
        st.dataframe(show[["drug", "lambda_max_nm", "medium", "eps", "a1_1", "source", "Status"]],
                     hide_index=True, width="stretch")
        lit_vals = [v for cell in lit["lambda_max_nm"] for v in lit_values(cell)]
        if df.empty:
            st.info("The rule-based method found no chromophore here, but the literature reports absorption. "
                    "The rule table is incomplete for this structure - add the group in tab 7.")
        elif lit_vals:
            pred = df["λmax (nm)"].astype(float).tolist()
            cols = st.columns(min(3, len(lit_vals)))
            for col, lv in zip(cols, lit_vals[:3]):
                nearest = min(pred, key=lambda p: abs(p - lv))
                col.metric(f"Literature {lv:.0f} nm", f"predicted {nearest:.0f} nm", f"{nearest - lv:+.0f} nm",
                           delta_color="off")
        st.caption("Literature λmax depends on solvent and pH - always compare in the same medium.")
    else:
        st.caption("No literature entry for this name yet. Add one in tab 7 (CSV upload) or edit data/uv_literature.csv.")


with tabs[4]:
    explore_tab()

# ----------------------------------------------------------------------------
# TAB 6 - Quiz
# ----------------------------------------------------------------------------
QUIZ = [
    ("Which transition is symmetry-forbidden and therefore weak (ε ≈ 10–100)?",
     ["σ → σ*", "n → π*", "π → π*", "n → σ*"], 1),
    ("A solution has absorbance 0.30. What is the approximate % transmittance?",
     ["5 %", "30 %", "50 %", "70 %"], 2),
    ("Adding more conjugated C=C bonds to a polyene will…",
     ["blue-shift λmax", "red-shift λmax", "not change λmax", "remove the absorption"], 1),
    ("Which cuvette material should you use for measurements at 250 nm?",
     ["Glass", "Polystyrene", "Quartz", "Any transparent plastic"], 2),
    ("Why are absorbances above ~1.5 unreliable?",
     ["Beer's law is invalid at any A", "Too little light reaches the detector; stray light dominates",
      "The solvent evaporates", "ε changes with wavelength"], 1),
]

with tabs[5]:
    st.header("Check yourself")
    answers = []
    for i, (q, opts, _) in enumerate(QUIZ):
        answers.append(st.radio(f"{i + 1}. {q}", opts, index=None, key=f"q{i}"))
    if st.button("Check answers"):
        score = 0
        for i, (q, opts, correct) in enumerate(QUIZ):
            if answers[i] is None:
                st.warning(f"Q{i + 1}: not answered.")
            elif opts.index(answers[i]) == correct:
                score += 1
                st.success(f"Q{i + 1}: correct.")
            else:
                st.error(f"Q{i + 1}: not quite - the answer is **{opts[correct]}**.")
        st.metric("Score", f"{score} / {len(QUIZ)}")


# ----------------------------------------------------------------------------
# TAB 7 - Literature database & functional-group guide
# ----------------------------------------------------------------------------
def literature_tab():
    st.header("Literature λmax and functional-group guide")
    sub = st.tabs(["💊 Drug λmax database", "🧩 Functional group → wavelength", "🔎 Reverse lookup"])

    # ---- drug database ----
    with sub[0]:
        lit = get_lit()
        up = st.file_uploader("Add your own rows (CSV with the same columns as the template below)", type="csv",
                              key="lit_up")
        if up is not None:
            try:
                extra = pd.read_csv(up, dtype=str).fillna("")
                for c in LIT_COLS:
                    if c not in extra.columns:
                        extra[c] = ""
                st.session_state["lit_extra"] = extra[LIT_COLS]
                lit = get_lit()
                st.success(f"Added {len(extra)} rows for this session.")
            except Exception:
                st.error("Could not read that CSV.")
        q1, q2 = st.columns([2, 1])
        text = q1.text_input("Search drug / synonym / class / medium", "")
        lo, hi = q2.slider("Show λmax within (nm)", 190, 800, (190, 800))
        mask = []
        for _, r in lit.iterrows():
            hay = " ".join(str(v) for v in r.values).lower()
            vals = lit_values(r["lambda_max_nm"])
            mask.append((text.lower() in hay) and any(lo <= v <= hi for v in vals))
        view = lit[mask] if len(lit) else lit
        n_ver = int((view["verified"].str.upper() == "Y").sum()) if len(view) else 0
        m1, m2 = st.columns(2)
        m1.metric("Entries shown", len(view))
        m2.metric("Verified against a source", f"{n_ver} / {len(view)}")
        if len(view) and n_ver < len(view):
            st.warning("Seed values are from general literature and are NOT yet checked. Before using any value in "
                       "a report or publication, confirm it in the IP / BP / USP monograph, Clarke's Analysis of Drugs "
                       "and Poisons, or the original paper, then change `verified` to Y and fill in `source`.")
        st.dataframe(view, hide_index=True, width="stretch")
        rows = []
        for _, r in view.iterrows():
            for i, v in enumerate(lit_values(r["lambda_max_nm"])):
                rows.append({"drug": r["drug"] + (f" ({r['medium']})" if r["medium"] else ""), "λmax": v,
                             "band": "main" if i == 0 else "other"})
        if rows:
            d = pd.DataFrame(rows)
            fig = go.Figure()
            for band, sym in (("main", "circle"), ("other", "circle-open")):
                s = d[d["band"] == band]
                fig.add_trace(go.Scatter(x=s["λmax"], y=s["drug"], mode="markers", name=band,
                                         marker=dict(size=11, symbol=sym)))
            fig.add_vrect(x0=400, x1=700, fillcolor="rgba(120,200,120,0.10)", line_width=0)
            fig.update_layout(height=max(320, 22 * d["drug"].nunique() + 120), xaxis_title="λmax (nm)",
                              xaxis_range=[190, 700], margin=dict(l=10, r=10, t=10, b=10),
                              legend=dict(orientation="h", y=-0.12))
            st.plotly_chart(fig, width="stretch")
            st.caption("Green band = visible region. Same drug can appear twice because λmax depends on the medium.")
        st.download_button("⬇ Download database (CSV)", lit.to_csv(index=False).encode("utf-8"),
                           "uv_literature.csv", "text/csv")
        with st.expander("How to add or verify entries"):
            st.markdown(
                "Edit `data/uv_literature.csv` on GitHub (pencil icon → commit) or upload rows above.\n\n"
                "- `lambda_max_nm`: main band first, others after semicolons, e.g. `267;373;444`\n"
                "- `eps`: molar absorptivity (L/mol/cm) if known; `a1_1`: specific absorbance A(1 %, 1 cm), "
                "the pharmacopoeial convention (ε = A1%1cm × MW / 10)\n"
                "- `medium`: solvent **and pH** - λmax shifts with both, so add a separate row per medium\n"
                "- `source`: monograph, book page or DOI; `verified`: Y only after you checked it\n"
                "- Synonyms are separated by semicolons (so names containing commas are safe)"
            )

    # ---- functional group table ----
    with sub[1]:
        fg = load_fg()
        q = st.text_input("Search group, example or transition (e.g. 'phenol', 'n→π*')", "", key="fg_q")
        view = fg[fg.apply(lambda r: q.lower() in " ".join(map(str, r.values)).lower(), axis=1)] if q else fg
        st.dataframe(view, hide_index=True, width="stretch")
        if len(view):
            fig = go.Figure(go.Bar(y=view["group"], x=view["lambda_max_nm"] - view["lambda_min_nm"],
                                   base=view["lambda_min_nm"], orientation="h",
                                   hovertext=view["example"], marker=dict(color="#4a6fa5")))
            fig.add_vrect(x0=400, x1=700, fillcolor="rgba(120,200,120,0.12)", line_width=0)
            fig.add_vrect(x0=200, x1=400, fillcolor="rgba(150,100,255,0.08)", line_width=0)
            fig.update_layout(height=max(320, 22 * len(view) + 120), xaxis_title="Typical λmax range (nm)",
                              xaxis_range=[110, 700], yaxis=dict(autorange="reversed"),
                              margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, width="stretch")
        st.markdown(
            """
**Rules of thumb**
- **More conjugation** → λmax moves to longer wavelength (red / bathochromic shift) and ε increases.
- **Auxochromes** (–OH, –OR, –NR₂) on a chromophore red-shift and intensify its bands.
- **Ionisation changes the spectrum:** phenol → phenolate shifts red in base; aniline → anilinium shifts blue in acid (it looks like benzene).
- **Polar solvents:** π→π* bands usually red-shift slightly; n→π* bands blue-shift (hydrogen bonding stabilises the lone pair).
- **ε tells you the transition type:** ε > 10,000 is allowed π→π*; ε < 100 is a forbidden n→π*.
"""
        )
        st.caption("Ranges are typical textbook values (e.g. Silverstein; Pavia; Mabry for flavonoids) and depend on solvent.")

    # ---- reverse lookup ----
    with sub[2]:
        st.write("Measured a λmax on an unknown compound? Find which groups could explain it.")
        r1, r2, r3 = st.columns(3)
        lam = r1.number_input("Observed λmax (nm)", 150.0, 800.0, 270.0, 1.0)
        tol = r2.slider("Tolerance (± nm)", 0, 40, 10)
        eps_obs = r3.number_input("Observed ε (0 = unknown)", 0.0, 500000.0, 0.0, 100.0)
        fg = load_fg()
        hits = fg[(fg["lambda_min_nm"] - tol <= lam) & (fg["lambda_max_nm"] + tol >= lam)].copy()
        if not hits.empty:
            centre = (hits["lambda_min_nm"] + hits["lambda_max_nm"]) / 2
            hits["distance (nm)"] = (centre - lam).abs().round(0)

            def eps_flag(r):
                if eps_obs <= 0 or pd.isna(r["eps_min"]) or pd.isna(r["eps_max"]):
                    return "?"
                return "✅" if r["eps_min"] / 3 <= eps_obs <= r["eps_max"] * 3 else "✗"

            hits["ε consistent?"] = hits.apply(eps_flag, axis=1)
            hits = hits.sort_values("distance (nm)")
            st.dataframe(hits[["group", "example", "transition", "lambda_min_nm", "lambda_max_nm", "eps_min",
                               "eps_max", "ε consistent?", "distance (nm)"]], hide_index=True, width="stretch")
            st.caption("Several groups can overlap at one wavelength - use ε, pH/solvent shifts and other techniques "
                       "(IR, NMR, MS) to decide. ε is matched within a factor of 3.")
        else:
            st.info("No group in the table matches. Increase the tolerance or add a row to data/functional_groups.csv.")


with tabs[6]:
    literature_tab()
