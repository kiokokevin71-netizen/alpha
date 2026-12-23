# ALPHA account-aware demo/live application

## Scope of this build

This release adds separate HFM Demo and Live account profiles, OS-vault credential storage, MT5 account identity verification, account switching and a Streamlit settings/dashboard interface.

**It is not yet a production trading terminal.** The four strategy agents remain incomplete and this build intentionally contains no order-submission route. Demo arming means the account execution gate is eligible/armed, not that strategies are ready to trade. Live accounts can be connected and inspected but cannot be armed by this application build.

## Requirements

- Windows 10/11 PC
- MetaTrader 5 desktop terminal installed and logged in/available
- Python 3.11+
- HFM MT5 account with the exact server name shown by HFM
- Hedging account mode (required because agents may independently hold opposing positions)

## Install

```powershell
cd alpha
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
streamlit run app.py
```

Open the local Streamlit URL printed in the terminal (normally http://localhost:8501).

## Account setup

1. Open Settings → Demo profile.
2. Enter HFM broker, numeric MT5 login, exact server name and trading password.
3. Save the profile. Password is stored through Python keyring in the Windows credential vault; it is not written to Git or the JSON profile metadata.
4. Repeat under Live profile to save a separate live account.
5. Select a profile under Connect / Switch account.
6. Live selection requires typing `SWITCH TO LIVE`; this confirms the account switch only. Live execution remains disarmed.

Switching accounts always disarms first. The connected account login/server/company/trade mode and hedging mode are checked against the selected profile.

## Important limitations

- This is a local Windows application because the MetaTrader5 Python package connects to a local MT5 terminal.
- The MT5 terminal must be available on the same PC.
- HFM company/server naming can vary by entity; if the broker identity check fails, do not bypass it. Verify the official account company and adapt the allow-list with evidence.
- This build does not yet implement full quote freshness/spread preflight, full reconciliation, basket/order execution, or any strategy signal generator.
- Do not connect a live account for trading until those components are implemented, reviewed and tested. The live account path here is inspection-only.
- Never paste account passwords into GitHub issues, chat logs or source files.
