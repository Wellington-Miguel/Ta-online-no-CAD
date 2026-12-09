from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import gspread
import pandas as pd
import streamlit as st
from google.oauth2.service_account import Credentials

TZ = ZoneInfo("America/Bahia")
FMT = "%Y-%m-%d %H:%M:%S"
HEADERS = ["id", "nome", "inicio", "fim", "motivo_fim"]
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
EXPIRE_H = int(st.secrets.get("auto_expire_hours", 4))  # libera sozinho se esquecerem de sair

st.set_page_config(page_title="Tá online no CAD?", page_icon="🏎️", layout="centered")


# ---------- utilidades de tempo ----------
def agora():
    return datetime.now(TZ)


def agora_str():
    return agora().strftime(FMT)


def parse(s):
    return datetime.strptime(str(s), FMT).replace(tzinfo=TZ)


def fmt_local(s):
    return parse(s).strftime("%d/%m/%Y %H:%M") if str(s).strip() else ""


def dur(mins):
    return f"{mins} min" if mins < 60 else f"{mins // 60}h{mins % 60:02d}"


# ---------- Google Sheets ----------
@st.cache_resource
def get_ws():
    creds = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=SCOPES)
    sh = gspread.authorize(creds).open_by_key(st.secrets["sheet_id"])
    try:
        ws = sh.worksheet("sessoes")
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet("sessoes", rows=2000, cols=5)
    if ws.row_values(1) != HEADERS:
        ws.update(range_name="A1:E1", values=[HEADERS])
    return ws


@st.cache_data(ttl=8)  # evita estourar a cota da API do Sheets com vários visitantes
def read_rows():
    return get_ws().get_all_records(numericise_ignore=["all"])


def open_row(rows):
    """Última sessão sem horário de saída -> (índice, linha) ou None."""
    for i in range(len(rows) - 1, -1, -1):
        if not str(rows[i]["fim"]).strip():
            return i, rows[i]
    return None


def close_row(i, motivo):
    r = i + 2  # +1 do cabeçalho, +1 porque o Sheets começa em 1
    get_ws().update(range_name=f"D{r}:E{r}", values=[[agora_str(), motivo]])
    read_rows.clear()


def load(force=False):
    if force:
        read_rows.clear()
    rows = read_rows()
    o = open_row(rows)
    if o and agora() - parse(o[1]["inicio"]) > timedelta(hours=EXPIRE_H):
        close_row(o[0], "expirou")
        rows = read_rows()
    return rows


def entrar(nome):
    rows = load(force=True)  # releitura imediata reduz a chance de duas pessoas entrarem juntas
    o = open_row(rows)
    if o:
        return False, o[1]["nome"]
    get_ws().append_row([len(rows) + 1, nome, agora_str(), "", ""], value_input_option="RAW")
    read_rows.clear()
    return True, nome


# ---------- interface ----------
st.title("🏎️ Tá online no CAD?")
st.caption("Kamikaze Racing Team · montagem do CAD")

if st.session_state.get("msg"):
    st.warning(st.session_state.pop("msg"))


@st.fragment(run_every=15)
def painel():
    rows = load()
    o = open_row(rows)
    if o:
        i, r = o
        mins = int((agora() - parse(r["inicio"])).total_seconds() // 60)
        st.error(f"🔴 **OCUPADO** — {r['nome']}")
        st.write(f"No CAD desde {fmt_local(r['inicio'])} ({dur(mins)})")
        if st.button("Sair / liberar o CAD", type="primary", width="stretch"):
            close_row(i, "saiu")
            st.rerun()
    else:
        st.success("🟢 **LIVRE** — ninguém está com o CAD aberto.")
        with st.form("entrar", clear_on_submit=True):
            nome = st.text_input("Seu nome", max_chars=40)
            ok = st.form_submit_button("Ficar online", type="primary", width="stretch")
        if ok:
            nome = " ".join(nome.split())
            if not nome:
                st.session_state["msg"] = "Digite seu nome."
            else:
                entrou, quem = entrar(nome)
                if not entrou:
                    st.session_state["msg"] = f"{quem} acabou de entrar no CAD."
            st.rerun()


painel()
st.caption(f"Libera sozinho após {EXPIRE_H}h · atualiza a cada 15s")

with st.expander("📜 Histórico"):
    chave = st.secrets.get("admin_key", "")
    liberado = True
    if chave:
        liberado = st.text_input("Chave de acesso", type="password") == chave
    if liberado:
        rows = load()
        if not rows:
            st.write("Sem registros ainda.")
        else:
            df = pd.DataFrame(rows)
            ini = pd.to_datetime(df["inicio"], format=FMT, errors="coerce")
            fim = pd.to_datetime(df["fim"], format=FMT, errors="coerce")
            df["duracao_min"] = ((fim - ini).dt.total_seconds() // 60).astype("Int64")
            df = df[["id", "nome", "inicio", "fim", "duracao_min", "motivo_fim"]]
            st.dataframe(df.iloc[::-1].head(100), width="stretch", hide_index=True)
            st.download_button(
                "Baixar CSV completo",
                df.to_csv(index=False).encode("utf-8-sig"),
                file_name="logs_cad.csv",
                mime="text/csv",
            )
    elif chave:
        st.caption("Digite a chave para ver o histórico.")
