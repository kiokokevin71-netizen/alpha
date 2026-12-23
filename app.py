from __future__ import annotations

import uuid

import streamlit as st

from alpha.accounts import AccountManager, AccountMode, AccountProfile, ExecutionState
from alpha.credential_store import CredentialStore
from alpha.mt5_adapter import MetaTrader5Adapter

st.set_page_config(page_title="ALPHA | Multi-Agent Terminal", page_icon="◈", layout="wide")

st.markdown("""
<style>
:root { color-scheme: dark; }
.stApp { background: #080d16; color: #e7edf6; }
[data-testid="stSidebar"] { background: #0c1421; border-right: 1px solid #1d2b40; }
.block-container { padding-top: 1.5rem; max-width: 1500px; }
.alpha-card { background: #101a29; border: 1px solid #23334b; border-radius: 12px; padding: 18px; }
.alpha-muted { color: #8fa2bb; font-size: 0.86rem; }
.alpha-value { font-size: 1.45rem; font-weight: 650; }
div[data-testid="stMetric"] { background: #101a29; border: 1px solid #23334b; padding: 12px; border-radius: 10px; }
</style>
""", unsafe_allow_html=True)

if "credential_store" not in st.session_state:
    st.session_state.credential_store = CredentialStore()
if "account_manager" not in st.session_state:
    try:
        st.session_state.account_manager = AccountManager(MetaTrader5Adapter())
        st.session_state.mt5_error = ""
    except RuntimeError as exc:
        st.session_state.account_manager = None
        st.session_state.mt5_error = str(exc)

store: CredentialStore = st.session_state.credential_store
manager: AccountManager | None = st.session_state.account_manager

st.title("◈ ALPHA")
st.caption("FOUR INDEPENDENT STRATEGY AGENTS  ·  HFM XAUUSD  ·  ACCOUNT-AWARE EXECUTION")

if manager is None:
    st.error(st.session_state.mt5_error)
    st.info("Install the application on the Windows PC that has the MetaTrader 5 terminal installed.")
else:
    active = manager.snapshot
    state = manager.execution_state
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Execution state", state.value)
    c2.metric("Account", manager.active_profile.mode.value if manager.active_profile else "NOT CONNECTED")
    c3.metric("Balance", f"{active.currency} {active.balance:,.2f}" if active else "—")
    c4.metric("Equity", f"{active.currency} {active.equity:,.2f}" if active else "—")

    dashboard, agents, settings, safety = st.tabs(["Overview", "Agents", "Settings", "Safety"])

    with dashboard:
        st.subheader("Account overview")
        if active:
            a, b, c, d = st.columns(4)
            a.metric("Free margin", f"{active.currency} {active.margin_free:,.2f}")
            b.metric("Used margin", f"{active.currency} {active.margin:,.2f}")
            c.metric("Margin level", f"{active.margin_level:,.1f}%")
            d.metric("Trading symbol", active.symbol)
            st.caption(f"Broker: {active.company} · Server: {active.server} · Login: {active.login}")
        else:
            st.warning("No verified trading account is connected. Execution remains disarmed.")
        st.markdown("### System readiness")
        st.info("The account connection layer is separate from strategy readiness. Agents with unfinished rule implementations must not submit orders.")

    with agents:
        st.subheader("Independent strategy agents")
        rows = [
            ("A1", "Barchart Intelligence", "Session-based", "Rule implementation pending"),
            ("A2", "MSNR Storyline", "Continuous", "Rulebook validation pending"),
            ("A3", "MSNR Apex Limit", "Continuous", "Apex geometry pending"),
            ("A4", "M15 Liquidity", "Continuous", "Sweep/rejection thresholds pending"),
        ]
        for code, name, cadence, status in rows:
            with st.container(border=True):
                left, mid, right = st.columns([2, 1, 2])
                left.markdown(f"**{code} · {name}**")
                mid.caption(cadence)
                right.warning(status)

    with settings:
        st.subheader("Trading account settings")
        st.caption("Save separate Demo and Live profiles. Passwords are stored in the operating system credential vault, not in the ALPHA config or repository.")
        mode_tab_demo, mode_tab_live = st.tabs(["Demo profile", "Live profile"])
        saved = store.profiles()

        def profile_form(mode: AccountMode) -> None:
            existing = next((p for p in saved if p["mode"] == mode.value), {})
            title = "Demo" if mode is AccountMode.DEMO else "Live"
            with st.form(f"profile_{mode.value.lower()}"):
                label = st.text_input("Profile name", value=existing.get("label", f"HFM {title}"))
                broker = st.text_input("Broker", value=existing.get("broker", "HFM"))
                login_text = st.text_input("MT5 login number", value=str(existing.get("login", "")))
                server = st.text_input("Exact MT5 server name", value=existing.get("server", ""))
                password = st.text_input("MT5 trading password", type="password", help="Stored in Windows Credential Manager via keyring.")
                submitted = st.form_submit_button(f"Save {title} profile", use_container_width=True)
            if submitted:
                if not login_text.isdigit() or not server.strip() or not password:
                    st.error("Enter a numeric login, exact server name and password.")
                elif broker.strip().lower() != "hfm":
                    st.error("This ALPHA build is configured for HFM only.")
                else:
                    profile_id = f"hfm-{mode.value.lower()}-{login_text}"
                    profile = {
                        "profile_id": profile_id,
                        "label": label.strip(),
                        "broker": "HFM",
                        "login": int(login_text),
                        "server": server.strip(),
                        "mode": mode.value,
                    }
                    try:
                        store.save_profile(profile, password)
                        st.success(f"{title} profile saved securely.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not save profile: {exc}")

        with mode_tab_demo:
            profile_form(AccountMode.DEMO)
        with mode_tab_live:
            profile_form(AccountMode.LIVE)

        st.divider()
        st.markdown("### Connect or switch account")
        if not saved:
            st.warning("Save a Demo or Live profile first.")
        else:
            choices = {f"{p['label']} · {p['mode']} · {p['login']} · {p['server']}": p for p in saved}
            selected_label = st.selectbox("Select account profile", list(choices))
            selected = choices[selected_label]
            live_ack = ""
            if selected["mode"] == AccountMode.LIVE.value:
                st.error("LIVE ACCOUNT — real-money trading account.")
                st.warning("Switching to Live connects the account but never arms live execution.")
                typed = st.text_input('Type "SWITCH TO LIVE" to confirm the account switch')
                live_ack = typed
            if st.button("Connect / Switch account", type="primary", use_container_width=True):
                if manager is None:
                    st.error("MT5 adapter unavailable.")
                else:
                    password = store.get_password(selected["profile_id"])
                    profile = AccountProfile(
                        profile_id=selected["profile_id"],
                        label=selected["label"],
                        broker=selected["broker"],
                        login=int(selected["login"]),
                        server=selected["server"],
                        mode=AccountMode(selected["mode"]),
                    )
                    result = manager.switch_account(profile, password or "", live_confirmation=live_ack)
                    if result.connected:
                        st.success(result.message)
                    else:
                        st.error(result.message)
                    st.rerun()

        if st.button("Disconnect account", use_container_width=True):
            if manager:
                manager.disconnect()
            st.warning("Disconnected. Execution is disarmed.")
            st.rerun()

    with safety:
        st.subheader("Execution safety")
        st.write(f"Current state: **{manager.execution_state.value}**")
        st.write("- Account switching always disarms before disconnecting.")
        st.write("- Demo account verification can arm the demo execution gate after identity and hedging checks.")
        st.write("- Live account verification only connects; it remains disarmed.")
        st.write("- No live-arm control is exposed in this build.")
        st.write("- Any failed account verification halts the connection.")
        st.error("Trading agents are not yet authorized to place orders. Their signal implementations, risk sizing and broker execution tests remain incomplete.")
