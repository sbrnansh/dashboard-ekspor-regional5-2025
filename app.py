"""Dashboard Ekspor Provinsi 2025 (Jatim, Bali, NTB, NTT).

Port dari model Power BI: HS_Detail, Country_by_Province, Cluster_Definitions.
Nilai dalam USD (FOB).
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).parent / "data"

st.set_page_config(page_title="Dashboard Ekspor Wilayah Regional V, 2025", page_icon="📦", layout="wide")

st.markdown(
    """
<style>
.block-container {padding-top: 1rem !important;}
header[data-testid="stHeader"] {display: none;}
.kpi {border: 1px solid rgba(128,128,128,.30); border-radius: 10px; padding: 14px 16px; min-height: 104px; margin-bottom: 1.2rem;}
.kpi-l {font-size: .85rem; opacity: .7;}
.kpi-v {font-size: 1.4rem; font-weight: 700; line-height: 1.25; margin-top: 2px;}
.kpi-s {font-size: .85rem; opacity: .7; margin-top: 2px;}
[data-baseweb="tab-list"] {gap: 8px;}
button[data-baseweb="tab"] {background: #EEF2F8; border: 1px solid #D5DEEC; border-radius: 8px; padding: 8px 18px; height: auto;}
button[data-baseweb="tab"] p {font-weight: 600; color: #2F4B7C;}
button[data-baseweb="tab"][aria-selected="true"] {background: #2F4B7C; border-color: #2F4B7C;}
button[data-baseweb="tab"][aria-selected="true"] p {color: #FFFFFF;}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"] {display: none;}
[data-testid="stCheckbox"] label[data-baseweb="checkbox"] > span:first-child,
[data-testid="stCheckbox"] label > span:first-child {border-radius: 50% !important;}
</style>
""",
    unsafe_allow_html=True,
)


# ---------- Data ----------
@st.cache_data
def load():
    hs = pd.read_csv(DATA / "HS_Detail.csv", dtype={"hs_code": str})
    hs["hs_code"] = hs["hs_code"].str.zfill(6)  # kode 5 digit kehilangan nol di depan
    ctry = pd.read_csv(DATA / "Country_by_Province.csv")
    rec = pd.read_csv(DATA / "Reconciliation.csv")
    notes = pd.read_csv(DATA / "Notes.csv")
    return hs, ctry, rec, notes

hs, ctry, rec, notes = load()
NAVY = "#2F4B7C"
BAR = "#5B7DB1"
PALET = ["#2F4B7C", "#5B7DB1", "#9DB4D6", "#2A8C8C", "#7FC4C4",
         "#C7B299", "#E0C9A6", "#8E7CC3", "#B7A9DB", "#A3A8B8"]
CL_COLOR = {n: PALET[i % len(PALET)] for i, n in enumerate(sorted(hs["cluster_name"].unique()))}
PROV_COLOR = {"Jawa Timur": "#2F4B7C", "NTB": "#2A8C8C", "Bali": "#E0C9A6", "NTT": "#8E7CC3"}
prov_all = sorted(hs["province_label"].unique())
country_all = sorted(ctry["destination"].unique())
prov_total = ctry.groupby("province_label")["value_usd"].sum()


def usd(v: float) -> str:
    for div, suf in ((1e9, " M"), (1e6, " jt"), (1e3, " rb")):
        if abs(v) >= div:
            return f"US$ {v / div:,.2f}{suf}"
    return f"US$ {v:,.0f}"

def cards(items, widths=None):
    """items: daftar (label, nilai, keterangan kecil)."""
    cols = st.columns(widths or len(items))
    for col, (label, value, sub) in zip(cols, items):
        col.markdown(
            f'<div class="kpi"><div class="kpi-l">{label}</div>'
            f'<div class="kpi-v">{value}</div><div class="kpi-s">{sub}&nbsp;</div></div>',
            unsafe_allow_html=True,
        )

def reset_negara():
    for k in list(st.session_state):
        if k.startswith("ctry_"):
            st.session_state[k] = False


# ---------- Header ----------
st.title("📦 Dashboard Ekspor Provinsi 2025")
st.caption("Ekspor Jawa Timur, Bali, NTB, dan NTT menurut provinsi asal barang (BPS, 2025)")

t1, t2, t3, t4 = st.tabs(["📍 Profil Provinsi", "🌏 Komposisi Klaster per Negara", "🏷️ Produk HS", "📝 Catatan & rekonsiliasi"])

# ---------- Tab 1: Profil Provinsi ----------
with t1:
    sel_col, _ = st.columns([1, 3])
    prov = sel_col.selectbox("Pilih provinsi", prov_all, key="prov_profil")
    h = hs[hs["province_label"] == prov]
    c = ctry[ctry["province_label"] == prov].sort_values("value_usd", ascending=False).copy()
    cl = h.groupby("cluster_name", as_index=False)["value_usd"].sum().sort_values("value_usd", ascending=False)
    total = cl["value_usd"].sum()
    cl["share_pct"] = cl["value_usd"] / total * 100
    c["share_pct"] = c["value_usd"] / c["value_usd"].sum() * 100
    top_cl, top_c = cl.iloc[0], c.iloc[0]

    cards([
        ("Total ekspor", usd(total), prov),
        ("Klaster terbesar", top_cl["cluster_name"], f"{top_cl['share_pct']:.1f}% ({usd(top_cl['value_usd'])})"),
        ("Negara tujuan terbesar", top_c["destination"], f"{top_c['share_pct']:.1f}% ({usd(top_c['value_usd'])})"),
        ("Jumlah negara tujuan", f"{(c['value_usd'] > 0).sum():,}", "negara"),
], widths=[1, 1.6, 1, 1])

    a, b = st.columns(2)
    a.markdown("**Komposisi ekspor per klaster**")
    fig = px.pie(cl, names="cluster_name", values="value_usd", hole=0.6,
             color="cluster_name", color_discrete_map=CL_COLOR)
    fig.update_traces(textinfo="percent", textposition="outside", sort=False,
                  marker=dict(line=dict(color="white", width=2)),
                  domain=dict(x=[0.0, 0.55]),
                  hovertemplate="<b>%{label}</b><br>US$ %{value:,.0f}<br>%{percent}<extra></extra>")
    fig.add_annotation(text=f"<b>{usd(total)}</b>", x=0.275, y=0.5, showarrow=False, font_size=15)
    fig.update_layout(
        height=430, margin=dict(l=30, r=0, t=10, b=10),
        legend=dict(x=0.6, y=0.5, font_size=11),
    )
    a.plotly_chart(fig, width="stretch")

    b.markdown("**Top 10 negara tujuan**")
    top = c.head(10).sort_values("value_usd")
    fig = px.bar(top, x="value_usd", y="destination", orientation="h",
                 text=top["share_pct"].map("{:.1f}%".format),
                 labels={"value_usd": "Nilai ekspor (USD)", "destination": ""},
                 color_discrete_sequence=[BAR])
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(height=430, margin=dict(l=0, r=30, t=10, b=0))
    b.plotly_chart(fig, width="stretch")

# ---------- Tab 2: Komposisi Klaster per Negara ----------
with t2:
    st.subheader("Komposisi Klaster per Negara")
    st.caption(
        "ⓘ Angka klaster adalah estimasi: ekspor produk provinsi dikalikan porsi negara terpilih. "
        "Ini alokasi proporsional, bukan data aktual per produk dan negara."
    )
    kpi_slot = st.container()  # kartu diisi setelah filter dibaca

    left, right = st.columns([1, 4.5])
    with left:
        with st.container(border=True):
            st.markdown("**Provinsi**")
            prov_sel = [p for p in prov_all if st.checkbox(p, value=True, key=f"prov_{p}")]
        with st.container(border=True):
            st.markdown("**Negara Tujuan**")
            st.button("Hapus pilihan negara", on_click=reset_negara, key="reset_negara")
            cari = st.text_input("Cari negara", key="cari_negara", placeholder="Ketik nama negara...",
                                 label_visibility="collapsed")
            for k in [k for k in st.session_state if k.startswith("ctry_")]:
                st.session_state[k] = st.session_state[k]  # simpan centang negara yang tersembunyi
            tampil = [n for n in country_all if cari.lower() in n.lower()]
            with st.container(height=380):
                if not tampil:
                    st.caption("Negara tidak ditemukan.")
                for n in tampil:
                    st.checkbox(n, key=f"ctry_{n}")
            country_sel = [n for n in country_all if st.session_state.get(f"ctry_{n}", False)]

    with right:
        if not prov_sel:
            st.warning("Pilih minimal satu provinsi.")
        else:
            c_prov = ctry[ctry["province_label"].isin(prov_sel)]
            c_sel = c_prov[c_prov["destination"].isin(country_sel)] if country_sel else c_prov
            h2 = hs[hs["province_label"].isin(prov_sel)]

            # Estimasi ekspor klaster = ekspor produk per provinsi x porsi negara terpilih di provinsi itu
            w = (c_sel.groupby("province_label")["value_usd"].sum() / prov_total).fillna(0)
            pc = h2.groupby(["province_label", "cluster_name"], as_index=False)["value_usd"].sum()
            pc["estimasi_usd"] = pc["value_usd"] * pc["province_label"].map(w).fillna(0)
            est = pc.groupby("cluster_name", as_index=False)["estimasi_usd"].sum()
            est = est[est["estimasi_usd"] > 0].sort_values("estimasi_usd", ascending=False)
            country_total = c_sel["value_usd"].sum()

            if est.empty:
                st.info("Tidak ada ekspor ke negara terpilih pada provinsi yang dipilih.")
            else:
                with kpi_slot:
                    pct = country_total / prov_total[prov_sel].sum() * 100
                    if country_sel:
                        kartu2 = ("Porsi dari ekspor provinsi",
                                  f"{pct:.2f}%" if pct < 1 else f"{pct:.1f}%",
                                  "ekspor ke negara terpilih dibanding total provinsi terpilih")
                    else:
                        kartu2 = ("Jumlah negara tujuan",
                                  f"{c_prov[c_prov['value_usd'] > 0]['destination'].nunique():,}",
                                  "negara dari provinsi terpilih")
                    cards([
                        ("Ekspor ke negara terpilih" if country_sel else "Ekspor semua negara",
                         usd(country_total), f"{len(prov_sel)} provinsi"),
                        kartu2,
                        ("Klaster terbesar (estimasi)", est.iloc[0]["cluster_name"], usd(est.iloc[0]["estimasi_usd"])),
                        ("Negara dipilih", f"{len(country_sel)} negara" if country_sel else "Semua negara",
                         ", ".join(country_sel) if 0 < len(country_sel) <= 3 else ""),
                    ], widths=[1, 1, 1.6, 1])

                fig = go.Figure(go.Funnel(
                    y=est["cluster_name"], x=est["estimasi_usd"],
                    text=est["estimasi_usd"].map(lambda v: f"<b>{usd(v)}</b>"), textinfo="text",
                    textposition="auto",
                    insidetextfont=dict(color="white", size=14),
                    outsidetextfont=dict(color="#1F2937", size=14),
                    marker=dict(color=BAR),
                ))
                fig.update_yaxes(automargin=True)
                fig.update_layout(height=470, margin=dict(l=0, r=0, t=10, b=0))
                st.plotly_chart(fig, width="stretch")

                judul = "Negara terpilih dan asal provinsinya" if country_sel else "Top 10 negara tujuan dan asal provinsinya"
                st.markdown(f"**{judul}**")
                st.caption("Panjang bar menunjukkan nilai ekspor ke tiap negara. Warna menunjukkan provinsi asal barang.")
                nb = c_sel.groupby(["destination", "province_label"], as_index=False)["value_usd"].sum()
                urutan = nb.groupby("destination")["value_usd"].sum().sort_values(ascending=False)
                if not country_sel:
                    urutan = urutan.head(10)
                nb = nb[nb["destination"].isin(urutan.index)]
                fig = px.bar(nb, x="value_usd", y="destination", color="province_label", orientation="h",
                             color_discrete_map=PROV_COLOR, custom_data=["province_label"],
                             category_orders={"province_label": prov_all},
                             labels={"value_usd": "Nilai ekspor (USD)", "destination": "", "province_label": "Provinsi"})
                fig.update_traces(hovertemplate="<b>%{customdata[0]} → %{y}</b><br>US$ %{x:,.0f}<extra></extra>")
                for negara, nilai in urutan.items():
                    fig.add_annotation(x=nilai, y=negara, text=usd(nilai), showarrow=False,
                                       xanchor="left", xshift=6, font_size=12)
                fig.update_yaxes(categoryorder="total ascending")
                fig.update_layout(barmode="stack", height=max(250, 45 * len(urutan) + 80),
                                  margin=dict(l=0, r=90, t=30, b=0),
                                  legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=""))
                st.plotly_chart(fig, width="stretch")

# ---------- Tab 3: Produk HS ----------
with t3:
    f1, f2 = st.columns([2, 3])
    prov3 = f1.multiselect("Provinsi", prov_all, default=prov_all, key="prov_hs")
    q = f2.text_input("Cari produk (kode HS / deskripsi)", key="q_hs").strip()
    h3 = hs[hs["province_label"].isin(prov3)]
    if q:
        h3 = h3[h3["hs_code"].str.contains(q, case=False, regex=False)
                | h3["description"].str.contains(q, case=False, regex=False, na=False)]
    if h3.empty:
        st.info("Tidak ada produk yang cocok dengan filter.")
    else:
        p = h3.groupby(["hs_code", "description", "cluster_name"], as_index=False)["value_usd"].sum()
        p["share_pct"] = p["value_usd"] / p["value_usd"].sum() * 100
        p = p.sort_values("value_usd", ascending=False).reset_index(drop=True)
        p.index += 1
        st.caption(f"{len(p):,} produk. Porsi dihitung terhadap total pada filter saat ini.")
        st.dataframe(
            p.rename(columns={"hs_code": "Kode HS", "description": "Deskripsi", "cluster_name": "Klaster",
                              "value_usd": "USD", "share_pct": "Porsi %"})
            .style.format({"USD": "{:,.0f}", "Porsi %": "{:.2f}"}),
            width="stretch", height=520,
        )

# ---------- Tab 4: Catatan & rekonsiliasi ----------
with t4:
    st.caption("Semua angka adalah nilai barang yang diekspor dalam USD (harga FOB, sesuai data BPS), bukan keuntungan.")

    st.subheader("Rekonsiliasi total per provinsi")
    st.caption("Tiga cara menghitung total ekspor dibandingkan. Selisih kecil berasal dari pembulatan di data sumber.")
    nama_prov = {"JAWA TIMUR": "Jawa Timur", "BALI": "Bali",
                 "NUSA TENGGARA BARAT": "NTB", "NUSA TENGGARA TIMUR": "NTT"}
    r = rec[["province", "reported_total_usd", "sum_hs_usd", "sum_country_usd", "status"]].copy()
    r["province"] = r["province"].replace(nama_prov)
    st.dataframe(
        r.rename(columns={"province": "Provinsi", "reported_total_usd": "Total resmi (USD)",
                          "sum_hs_usd": "Total dari produk (USD)", "sum_country_usd": "Total dari negara (USD)",
                          "status": "Status"})
        .style.format({"Total resmi (USD)": "{:,.0f}", "Total dari produk (USD)": "{:,.0f}",
                       "Total dari negara (USD)": "{:,.0f}"}),
        width="stretch", hide_index=True,
    )

    st.subheader("Catatan metodologi")
    st.dataframe(notes, width="stretch", hide_index=True)