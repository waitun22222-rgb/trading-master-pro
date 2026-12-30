import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import requests
import os
import json
import xml.etree.ElementTree as ET
from urllib.parse import quote
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo
from datetime import datetime, timedelta, timezone
from statistics import median

# --- App ၏ အပြင်အဆင် သတ်မှတ်ခြင်း ---
st.set_page_config(page_title="Trading Master Pro", page_icon="📈", layout="wide"); st.markdown("<style>div[data-baseweb='tab-list']{transform:rotateX(180deg);overflow-x:auto;overflow-y:hidden;scrollbar-width:thin;}div[data-baseweb='tab-list'] button[data-baseweb='tab']{transform:rotateX(180deg);}div[data-baseweb='tab-highlight']{top:0 !important;bottom:auto !important;}[data-testid='stHorizontalBlock']{align-items:flex-start;}[data-testid='stSelectbox'] div[data-baseweb='select']>div{min-height:2.5rem;height:2.5rem;align-items:center;}</style>", unsafe_allow_html=True)  # tab scrollbar at bottom (not top); even selectbox heights

# Diary / Lot Size Calculator / Backtesting tabs are hidden for now
# (Wai, 2026-12-18: too many tabs). Code is kept intact below.
# To re-enable all three tabs, change this one line to True.
SHOW_EXTRA_TABS = False

# ==========================================
# Language Controller
# ==========================================
st.sidebar.header("⚙️ Settings")
language = st.sidebar.radio("Language / ဘာသာစကား", ["Myanmar (မြန်မာ)", "English"])

def t(mm_text, en_text):
    return mm_text if language == "Myanmar (မြန်မာ)" else en_text

st.title(t("📈 Trading Master Pro", "📈 Trading Master Pro"))

# --- Live clock (Myanmar time, updates every second, no app rerun) ---
_is_mm = (language == "Myanmar (မြန်မာ)")
_clock_locale = "my-MM" if _is_mm else "en-GB"
_clock_numbering = "mymr" if _is_mm else "latn"
_clock_label = "🕐 မြန်မာစံတော်ချိန်" if _is_mm else "🕐 Myanmar Time (Yangon)"
_clock_tz = st.session_state.get("clock_timezone", "Asia/Yangon"); _clock_label = _clock_label if _clock_tz == "Asia/Yangon" else "Timezone: " + _clock_tz; _clock_color = "#FFFFFF" if st.session_state.get("bn_dark_toggle", True) else "#000000"; _clock_html = f"""
<div id="live-clock" style="font-size:20px; font-weight:600; color:{_clock_color}; padding:2px 0 8px 0;">—</div>
<script>
function tickClock() {{
  var now = new Date();
  var timeFmt = new Intl.DateTimeFormat("{_clock_locale}", {{timeZone: "{_clock_tz}", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false, numberingSystem: "{_clock_numbering}"}});
  var dateFmt = new Intl.DateTimeFormat("{_clock_locale}", {{timeZone: "{_clock_tz}", weekday: "long", year: "numeric", month: "long", day: "numeric", numberingSystem: "{_clock_numbering}"}});
  document.getElementById("live-clock").innerHTML = "<b>{_clock_label}:</b> " + timeFmt.format(now) + " &nbsp;•&nbsp; " + dateFmt.format(now);
}}
tickClock();
setInterval(tickClock, 1000);
</script>
"""
components.html(_clock_html, height=45)

st.markdown("---")

# ==========================================
# Pairs — 117 USDT pairs: crypto + stock tokens (expanded 2026-12-29).
# Stock tokens included; 1000x names where needed (1000PEPE/1000SHIB/1000BONK).
# Categories kept: All / Stock / Forex / Crypto.
# ==========================================
DEFAULT_PAIRS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "HYPEUSDT", "SUIUSDT",
                 "COMPUSDT", "SNDKUSDT", "SPCXUSDT", "NVDAUSDT", "XAUUSDT", "BNBUSDT"]
ALL_PAIRS = DEFAULT_PAIRS + ["AAVEUSDT", "ACTUSDT", "ADAUSDT", "AIXBTUSDT",
    "ALGOUSDT", "APTUSDT", "ARBUSDT", "ATOMUSDT", "AVAXUSDT", "AXSUSDT",
    "BCHUSDT", "CHZUSDT", "DASHUSDT", "DOGEUSDT", "DOTUSDT", "EIGENUSDT",
    "ENAUSDT", "ENJUSDT", "ETCUSDT", "FARTCOINUSDT", "FETUSDT", "FILUSDT",
    "FLOWUSDT", "GOATUSDT", "GRTUSDT", "HBARUSDT", "ICPUSDT", "IMXUSDT",
    "INJUSDT", "JUPUSDT", "KASUSDT", "LDOUSDT", "LINKUSDT", "LTCUSDT",
    "MANAUSDT", "MOVEUSDT", "NEARUSDT", "ONDOUSDT", "OPUSDT", "PENDLEUSDT",
    "PNUTUSDT", "RENDERUSDT", "SANDUSDT", "SDBUSDT", "SEIUSDT", "STXUSDT", "TAOUSDT",
    "THETAUSDT", "TIAUSDT", "TRXUSDT", "UNIUSDT", "VETUSDT", "VIRTUALUSDT",
    "WIFUSDT", "WLDUSDT", "XLMUSDT", "XMRUSDT", "XRPUSDT", "XTZUSDT", "ZECUSDT",     "1000PEPEUSDT", "1000SHIBUSDT", "1000BONKUSDT", "CRVUSDT", "GALAUSDT", "APEUSDT",     "DYDXUSDT", "SNXUSDT", "1INCHUSDT", "ZILUSDT", "ROSEUSDT", "KAVAUSDT", "CELOUSDT",     "QTUMUSDT", "ICXUSDT", "ASTRUSDT", "SKLUSDT", "ANKRUSDT", "ZRXUSDT", "UMAUSDT",     "KSMUSDT", "NEOUSDT", "IOTAUSDT", "EGLDUSDT", "PYTHUSDT", "JTOUSDT", "WUSDT",     "ARKMUSDT", "GMTUSDT", "ETHFIUSDT",     "TSLAUSDT", "AAPLUSDT", "MSFTUSDT", "AMZNUSDT", "METAUSDT", "GOOGLUSDT", "AMDUSDT",     "AVGOUSDT", "PLTRUSDT", "NFLXUSDT", "MUUSDT", "COINUSDT", "MSTRUSDT", "HOODUSDT",     "CRCLUSDT", "INTCUSDT"]
# Forex pairs (32) — data comes from Yahoo Finance.
FX_PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "NZDUSD", "USDCAD",
            "USDCHF", "EURJPY", "GBPJPY", "EURGBP", "AUDJPY", "EURAUD",
            "GBPCHF", "EURCHF", "AUDNZD", "CADJPY", "CHFJPY", "NZDJPY", "GBPAUD", "GBPCAD", "GBPNZD", "EURCAD", "EURNZD", "AUDCHF", "AUDCAD", "NZDCHF", "NZDCAD", "CADCHF", "USDSGD", "USDHKD", "USDZAR", "USDMXN", "USDPLN", "USDSEK"]
FX_YAHOO = {p: f"{p}=X" for p in FX_PAIRS}

# Tab 2 pickers — US stocks, metals & oil (Yahoo Finance symbols).
US_STOCKS = {"NVDA": "Nvidia", "SNDK": "SanDisk", "AAPL": "Apple", "MSFT": "Microsoft",
             "AMZN": "Amazon", "GOOGL": "Alphabet (Google)", "META": "Meta", "TSLA": "Tesla",
             "AMD": "AMD", "NFLX": "Netflix", "AVGO": "Broadcom", "PLTR": "Palantir", "MU": "Micron", "COIN": "Coinbase", "MSTR": "Strategy", "HOOD": "Robinhood", "CRCL": "Circle", "INTC": "Intel", "JPM": "JPMorgan", "V": "Visa", "MA": "Mastercard", "UNH": "UnitedHealth", "HD": "Home Depot", "PG": "Procter & Gamble", "JNJ": "Johnson & Johnson", "WMT": "Walmart", "BAC": "Bank of America", "XOM": "Exxon Mobil", "CVX": "Chevron", "COST": "Costco", "ORCL": "Oracle", "CRM": "Salesforce", "QCOM": "Qualcomm", "UBER": "Uber", "PYPL": "PayPal", "DIS": "Disney"}
METALS = {"GC=F": "Gold (XAU/USD)", "SI=F": "Silver (XAG/USD)", "PL=F": "Platinum"}
OILS = {"BZ=F": "Brent", "CL=F": "WTI"}
WHITELIST_FILE = "pair_whitelist.json"

def load_whitelist():
    """Returns (pairs, only_whitelist). Old list-format file still works."""
    try:
        if os.path.exists(WHITELIST_FILE):
            with open(WHITELIST_FILE) as f:
                saved = json.load(f)
            if isinstance(saved, dict):
                wl = [p for p in saved.get("pairs", []) if p in ALL_PAIRS + FX_PAIRS]
                return (wl if wl else list(DEFAULT_PAIRS), bool(saved.get("only", False)))
            wl = [p for p in saved if p in ALL_PAIRS + FX_PAIRS]
            if wl:
                return wl, False
    except Exception:
        pass
    return list(DEFAULT_PAIRS), False

def save_whitelist(pairs, only=False):
    try:
        with open(WHITELIST_FILE, "w") as f:
            json.dump({"pairs": pairs, "only": bool(only)}, f)
    except Exception:
        pass

if "whitelist" not in st.session_state:
    st.session_state["whitelist"], st.session_state["only_whitelist"] = load_whitelist()
PA_PAIRS = ALL_PAIRS + FX_PAIRS

_tab_labels = [
    t("📊 1. Technical Analysis", "📊 1. Technical Analysis"),
    t("🌍 2. Fundamental Analysis", "🌍 2. Fundamental Analysis"),
    t("📝 3. Daily Setup", "📝 3. Daily Setup"),
    t("🧠 4. Trading Psychology", "🧠 4. Trading Psychology"),
    t("📓 5. Trading Diary", "📓 5. Trading Diary"),
    t("🧮 6. Lot Size Calculator", "🧮 6. Lot Size Calculator"),
    t("📊 7. Backtesting", "📊 7. Backtesting"),
    # Financial Literacy is tab 8 with extra tabs, tab 5 without them.
    t("💰 8. ငွေကြေး ပညာပေး", "💰 8. Financial Literacy") if SHOW_EXTRA_TABS
    else t("💰 5. ငွေကြေး ပညာပေး", "💰 5. Financial Literacy"),
]
if SHOW_EXTRA_TABS:
    tabs = st.tabs(_tab_labels)
else:
    _visible_tabs = st.tabs([_tab_labels[0], _tab_labels[1], _tab_labels[2],
                             _tab_labels[3], _tab_labels[7]])
    # Keep original indices: tabs[4]/[5]/[6] (Diary/Lot/Backtesting) are
    # None and their sections are skipped via SHOW_EXTRA_TABS guards.
    tabs = [_visible_tabs[0], _visible_tabs[1], _visible_tabs[2],
            _visible_tabs[3], None, None, None, _visible_tabs[4]]

tv_symbols = {
    "BTC/USDT": "BINANCE:BTCUSDT",
    "ETH/USDT": "BINANCE:ETHUSDT",
    "XAU/USD": "OANDA:XAUUSD",
    "EUR/USD": "FX:EURUSD",
    "GBP/USD": "FX:GBPUSD",
    "DXY": "TVC:DXY"
}

DIARY_FILE = "trading_diary.csv"
DIARY_IMG_DIR = "diary_images"

# ==========================================
# Data helpers (no API key needed)
# ==========================================
@st.cache_data(ttl=300)
def fetch_yahoo(symbol):
    """Yahoo Finance quote: (price, change_percent) or (None, None)."""
    try:
        r = requests.get(
            f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=5d&interval=1d",
            headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        meta = r.json()["chart"]["result"][0]["meta"]
        return meta.get("regularMarketPrice"), meta.get("regularMarketChangePercent")
    except Exception:
        return None, None

@st.cache_data(ttl=600)
def fetch_stock_analysis(symbol):
    """1y daily closes from Yahoo chart API -> trend/momentum/levels dict, or None."""
    try:
        r = requests.get(
            f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1y&interval=1d",
            headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        res = r.json()["chart"]["result"][0]
        closes = [c for c in res["indicators"]["quote"][0]["close"] if c is not None]
        if len(closes) < 60:
            return None
        price = closes[-1]
        return {
            "price": price,
            "chg": res["meta"].get("regularMarketChangePercent"),
            "chg_1w": (price / closes[-6] - 1) * 100 if len(closes) >= 6 else None,
            "chg_1m": (price / closes[-23] - 1) * 100 if len(closes) >= 23 else None,
            "ma50": sma(closes, 50), "ma200": sma(closes, 200),
            "rsi": rsi_wilder(closes, 14),
            "hi52": max(closes), "lo52": min(closes),
        }
    except Exception:
        return None

def stock_analysis_text(a, symbol, name):
    """Short complete analysis (3 lines) for a picked US stock — Burmese + English."""
    price, ma50, ma200 = a["price"], a["ma50"], a["ma200"]
    rsi, hi52, lo52 = a["rsi"], a["hi52"], a["lo52"]
    # --- trend ---
    if ma200 is not None and ma50 is not None:
        if price > ma50 and price > ma200:
            trend_mm = f"အတက်လမ်းကြောင်း ထဲမှာ — MA50 ({fmt_p(ma50)}) ရော MA200 ({fmt_p(ma200)}) ရော အပေါ်မှာရှိတယ်"
            trend_en = f"in an uptrend — above both MA50 ({fmt_p(ma50)}) and MA200 ({fmt_p(ma200)})"
        elif price < ma50 and price < ma200:
            trend_mm = f"အကျလမ်းကြောင်း ထဲမှာ — MA50 ({fmt_p(ma50)}) ရော MA200 ({fmt_p(ma200)}) ရော အောက်မှာရှိတယ်"
            trend_en = f"in a downtrend — below both MA50 ({fmt_p(ma50)}) and MA200 ({fmt_p(ma200)})"
        else:
            trend_mm = f"လမ်းကြောင်း မရှင်းသေးဘူး — MA50 နဲ့ MA200 သဘောမတူဘူး (MA50 {fmt_p(ma50)}, MA200 {fmt_p(ma200)})"
            trend_en = f"trend unclear — MA50 and MA200 disagree (MA50 {fmt_p(ma50)}, MA200 {fmt_p(ma200)})"
    elif ma50 is not None:
        trend_mm = f"MA200 data မလုံလောက် (သမိုင်း တိုသေးတယ်) — MA50 ({fmt_p(ma50)}) နဲ့ပဲ စစ်ထားတယ်"
        trend_en = f"not enough MA200 data (short history) — checked with MA50 ({fmt_p(ma50)}) only"
    else:
        trend_mm = "Trend တွက်မရပါ (data မလုံလောက်)"
        trend_en = "Trend n/a (not enough data)"
    # --- momentum ---
    if rsi is not None:
        if rsi >= 70:
            mom_mm = f"RSI {rsi:.0f} — Overbought (အရမ်းတက်နေပြီ)၊ အနားယူတာ (Pullback) ဖြစ်နိုင်တယ်"
            mom_en = f"RSI {rsi:.0f} — overbought, a pullback is possible"
        elif rsi <= 30:
            mom_mm = f"RSI {rsi:.0f} — Oversold (အရမ်းကျနေပြီ)၊ ပြန်တက်ဖို့ ဖြစ်နိုင်တယ်"
            mom_en = f"RSI {rsi:.0f} — oversold, a bounce is possible"
        else:
            mom_mm = f"RSI {rsi:.0f} — ပုံမှန်အခြေအနေ (Overbought / Oversold မဟုတ်ဘူး)"
            mom_en = f"RSI {rsi:.0f} — neutral (neither overbought nor oversold)"
    else:
        mom_mm = "RSI တွက်မရပါ"
        mom_en = "RSI n/a"
    chg1m = a["chg_1m"]
    if chg1m is not None:
        mom_mm += f" · 1 လ အတွင်း {chg1m:+.1f}% {'တက်ထား' if chg1m >= 0 else 'ကျထား'}တယ်"
        mom_en += f" · {chg1m:+.1f}% over the last month"
    # --- key levels ---
    from_high = (price / hi52 - 1) * 100
    below = [x for x in (lo52, ma200) if x is not None and x < price]
    sup = max(below) if below else lo52
    lvl_mm = (f"52-Week High {fmt_p(hi52)} ကနေ {abs(from_high):.0f}% အောက်မှာရှိတယ် · "
              f"Support အနီးဆုံး {fmt_p(sup)} · Resistance {fmt_p(hi52)}")
    lvl_en = (f"{abs(from_high):.0f}% below its 52-week high {fmt_p(hi52)} · "
              f"nearest support {fmt_p(sup)} · resistance {fmt_p(hi52)}")
    mm = (f"**{symbol} ({name}) သုံးသပ်ချက်:**\n"
          f"• **Trend:** {trend_mm}\n"
          f"• **Momentum:** {mom_mm}\n"
          f"• **Key Levels:** {lvl_mm}")
    en = (f"**{symbol} ({name}) analysis:**\n"
          f"• **Trend:** {trend_en}\n"
          f"• **Momentum:** {mom_en}\n"
          f"• **Key Levels:** {lvl_en}")
    return t(mm, en)

@st.cache_data(ttl=86400)
def fetch_stock_fundamentals(symbol):
    """Yahoo quoteSummary fundamentals via the crumb flow (no API key).
    Prices cross-checked 2026-11-30: quoteSummary prices match the chart API
    (AAPL 353.48, MSFT 490.85, NVDA 150.99, SNDK 89.50). Cached 24h —
    fundamentals change slowly. Returns a dict, or None if Yahoo refuses."""
    try:
        s = requests.Session()
        s.headers.update({"User-Agent": "Mozilla/5.0"})
        s.get("https://fc.yahoo.com", timeout=10)
        crumb = s.get("https://query1.finance.yahoo.com/v1/test/getcrumb",
                      timeout=10).text.strip()
        if not crumb or "<" in crumb or "crumb" in crumb.lower():
            return None
        r = s.get(
            f"https://query1.finance.yahoo.com/v10/finance/quoteSummary/{symbol}"
            f"?modules=defaultKeyStatistics,financialData,price&crumb={crumb}",
            timeout=15)
        res = r.json()["quoteSummary"]["result"][0]
        ks = res.get("defaultKeyStatistics", {})
        fd = res.get("financialData", {})
        pr = res.get("price", {})

        def raw(m, k):
            v = m.get(k)
            return v.get("raw") if isinstance(v, dict) else None

        price = raw(pr, "regularMarketPrice")
        t_eps = raw(ks, "trailingEps")
        pe_trail = raw(ks, "trailingPE") or (price / t_eps if price and t_eps else None)
        # NOTE: Yahoo returns debtToEquity raw in percent points (14.31 = 14.31%),
        # while the other growth/margin ratios come as decimals — divide by 100.
        de_raw = raw(fd, "debtToEquity")
        return {
            "pe_trail": pe_trail, "pe_fwd": raw(ks, "forwardPE"),
            "peg": raw(ks, "pegRatio"), "pb": raw(ks, "priceToBook"),
            "rev_g": raw(fd, "revenueGrowth"), "earn_g": raw(fd, "earningsGrowth"),
            "margin": raw(fd, "profitMargins"), "roe": raw(fd, "returnOnEquity"),
            "de": (de_raw / 100) if de_raw is not None else None,
            "div_y": raw(ks, "dividendYield"),
        }
    except Exception:
        return None

def fundamental_checklist_rows(f):
    """Pre-buy checklist table (label, value, verdict) for a stock's fundamentals."""
    def fmt_pct(x):
        return f"{x * 100:.1f}%" if x is not None else "—"

    def band_low(x, lo, hi):
        # lower is better: <= lo ✅, <= hi ⚠️, else ❌
        if x is None:
            return "—"
        return "✅" if x <= lo else ("⚠️" if x <= hi else "❌")

    def band_high(x, hi, mid):
        # higher is better: >= hi ✅, >= mid ⚠️, else ❌
        if x is None:
            return "—"
        return "✅" if x >= hi else ("⚠️" if x >= mid else "❌")

    pe, pef, peg = f.get("pe_trail"), f.get("pe_fwd"), f.get("peg")
    rows = [
        (t("P/E Ratio — ဈေး ÷ တစ်ရှယ်ယာ အမြတ်", "P/E ratio — price ÷ earnings per share"),
         f"{pe:.1f}" if pe else "—", band_low(pe, 15, 25)),
        (t("Forward P/E — နောက်နှစ် အမြတ်နဲ့ တွက်တဲ့ P/E", "Forward P/E — on next-year earnings"),
         f"{pef:.1f}" if pef else "—", band_low(pef, 15, 25)),
        (t("PEG Ratio — P/E ကို Growth နဲ့ နှိုင်းတာ", "PEG ratio — P/E relative to growth"),
         f"{peg:.2f}" if peg else "—", band_low(peg, 1, 2)),
        (t("Revenue Growth (YoY) — ရောင်းအား တိုးနှုန်း", "Revenue growth (YoY)"),
         fmt_pct(f.get("rev_g")), band_high(f.get("rev_g"), 0.15, 0.0)),
        (t("Earnings Growth (YoY) — အမြတ် တိုးနှုန်း", "Earnings growth (YoY)"),
         fmt_pct(f.get("earn_g")), band_high(f.get("earn_g"), 0.15, 0.0)),
        (t("Profit Margin — အမြတ် ရာခိုင်နှုန်း", "Profit margin"),
         fmt_pct(f.get("margin")), band_high(f.get("margin"), 0.20, 0.10)),
        (t("ROE — ရှယ်ယာရှင် အရင်းအနှီးအပေါ် အမြတ်", "Return on equity (ROE)"),
         fmt_pct(f.get("roe")), band_high(f.get("roe"), 0.15, 0.10)),
        (t("Debt / Equity — အကြွေး များလား", "Debt / equity"),
         fmt_pct(f.get("de")), band_low(f.get("de"), 0.5, 1.0)),
        (t("Dividend Yield — နှစ်စဉ် အမြတ်ဝေစု", "Dividend yield"),
         fmt_pct(f.get("div_y")) if f.get("div_y") else (t("မပေးပါ", "none") if f.get("div_y") == 0 else "—"), "ℹ️"),
    ]
    return pd.DataFrame([
        {t("စစ်ဆေးချက်", "Check"): lab, t("တန်ဖိုး", "Value"): val,
         t("အကဲဖြတ်", "Verdict"): v}
        for lab, val, v in rows])

@st.cache_data(ttl=300)
def fetch_binance_ticker(symbol):
    """24h ticker from Binance public data API."""
    try:
        r = requests.get(
            f"https://data-api.binance.vision/api/v3/ticker/24hr?symbol={symbol}",
            timeout=10)
        d = r.json()
        return float(d["lastPrice"]), float(d["priceChangePercent"])
    except Exception:
        return None, None

@st.cache_data(ttl=300)
def fetch_futures_ticker(symbol):
    """24h ticker for a Futures pair — incl. stock/commodity perps
    (SNDK/SPCX/NVDA/XAU) that have no Spot pair: Futures endpoint first,
    Spot endpoint as fallback."""
    for url in (f"https://www.binance.com/fapi/v1/ticker/24hr?symbol={symbol}",
                f"https://data-api.binance.vision/api/v3/ticker/24hr?symbol={symbol}"):
        try:
            r = requests.get(url, timeout=10)
            d = r.json()
            return float(d["lastPrice"]), float(d["priceChangePercent"])
        except Exception:
            continue
    return None, None

def price_fmt(p):
    """Dollar format by magnitude — for Tab 2 picker metrics."""
    if p is None:
        return "${:,.2f}"
    if p >= 1000:
        return "${:,.0f}"
    if p >= 1:
        return "${:,.2f}"
    return "${:,.4f}"

@st.cache_data(ttl=600)
def fetch_coingecko_global():
    """(BTC dominance %, ETH dominance %, total mcap USD, mcap 24h %) or Nones."""
    try:
        r = requests.get("https://api.coingecko.com/api/v3/global", timeout=10)
        d = r.json()["data"]
        return (d["market_cap_percentage"].get("btc"),
                d["market_cap_percentage"].get("eth"),
                d["total_market_cap"].get("usd"),
                d.get("market_cap_change_percentage_24h_usd"))
    except Exception:
        return None, None, None, None

@st.cache_data(ttl=300)
def fetch_funding_oi(symbol):
    """(funding rate per 8h as a fraction, open interest in USD) for a
    Futures pair, or (None, None)."""
    try:
        r = requests.get(f"https://www.binance.com/fapi/v1/premiumIndex?symbol={symbol}", timeout=10)
        d = r.json()
        fr = float(d["lastFundingRate"])
        mark = float(d["markPrice"])
        r2 = requests.get(f"https://www.binance.com/fapi/v1/openInterest?symbol={symbol}", timeout=10)
        oi = float(r2.json()["openInterest"]) * mark
        return fr, oi
    except Exception:
        return None, None

# --- Central bank calendar (Tab 2) ---
FF_CALENDAR_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
YGN = ZoneInfo("Asia/Yangon")
CB_KEYWORDS = ["fomc", "federal reserve", "interest rate", "monetary policy",
               "rate decision", "rate statement", "minutes", "press conference",
               "ecb", "boj", "boe", "rba", "boc", "snb", "rbnz",
               "powell", "lagarde", "ueda", "bailey", "bullock"]

@st.cache_data(ttl=3600)
def fetch_ff_calendar():
    """Forex Factory this-week calendar: list of event dicts, or []."""
    try:
        r = requests.get(FF_CALENDAR_URL, timeout=10)
        return r.json()
    except Exception:
        return []

def impact_label(impact):
    return {"High": t("🔴 အရေးကြီး", "🔴 High — Important"),
            "Medium": t("🟡 အလယ်အလတ်", "🟡 Medium"),
            "Low": t("⚪ သာမန်", "⚪ Low")}.get(impact, impact)

# Next rate decisions — dates verified 2026-11-30 from the banks' official
# calendars (via marketupdate.net / rora.trade / forexdecider.com).
# Times are Yangon time. Rows auto-hide once their date has passed.
# (bank_en, bank_mm, "YYYY-MM-DD HH:MM" Yangon or "YYYY-MM-DD", note)
NEXT_RATE_DECISIONS = [
    ("RBA — Australia", "RBA — သြစတြေးလျ", "2026-12-08 10:00", ""),
    ("RBNZ — New Zealand", "RBNZ — နယူးဇီလန်", "2026-12-09 07:30", "Monetary Policy Statement"),
    ("BoC — Canada", "BoC — ကနေဒါ", "2026-12-09 21:15", ""),
    ("Fed (FOMC) — USA", "Fed (FOMC) — အမေရိကန်", "2026-12-10 01:30", "Statement + Dot Plot · Presser 02:00"),
    ("SNB — Switzerland", "SNB — ဆွစ်ဇာလန်", "2026-12-10 15:00", ""),
    ("BoE — UK", "BoE — ဗြိတိန်", "2026-12-17 18:30", ""),
    ("ECB — Euro area", "ECB — ဥရောပ", "2026-12-17 19:45", "Staff projections · Presser ~20:15"),
    ("BoJ — Japan", "BoJ — ဂျပန်", "2026-12-18", "အချိန်အတိအကျ မရှိ — နေ့လည် JST ဝန်းကျင်"),
    ("Fed (FOMC) — USA", "Fed (FOMC) — အမေရိကန်", "2027-01-28 01:30", "2027 ပထမ Meeting (Jan 26–27)"),
]

@st.cache_data(ttl=600)
def fetch_fear_greed():
    """Crypto Fear & Greed Index: (value, classification) or (None, None)."""
    try:
        r = requests.get("https://api.alternative.me/fng/?limit=1", timeout=10)
        d = r.json()["data"][0]
        return int(d["value"]), d["value_classification"]
    except Exception:
        return None, None

@st.cache_data(ttl=600)
def fetch_news(query, n=4):
    """Google News RSS: list of (title, source, time_yangon, link)."""
    try:
        url = f"https://news.google.com/rss/search?q={quote(query)}&hl=en-US&gl=US&ceid=US:en"
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        root = ET.fromstring(r.content)
        out = []
        for it in root.findall(".//item")[:n]:
            title = (it.findtext("title", "") or "").strip()
            link = (it.findtext("link", "") or "").strip()
            src = (it.findtext("source", "") or "").strip()
            pub = (it.findtext("pubDate", "") or "").strip()
            try:
                when = parsedate_to_datetime(pub).astimezone(ZoneInfo("Asia/Yangon")).strftime("%m-%d %H:%M")
            except Exception:
                when = pub
            if title and link:
                out.append((title[:110], src, when, link))
        return out
    except Exception:
        return []

# ==========================================
# TAB 1: Technical Analysis — Price Action Toolkit (no embedded chart;
# Wai does charting directly in TradingView)
# ==========================================
TV_MAP = {"NVDAUSDT": "NASDAQ:NVDA", "SNDKUSDT": "NASDAQ:SNDK"}

def chart_link_buttons(pair):
    """TradingView chart route for a pair: opens the pair directly."""
    is_fx = pair in FX_PAIRS
    tv_sym = f"FX:{pair}" if is_fx else TV_MAP.get(pair, f"BINANCE:{pair}")
    st.subheader(t("📈 Chart ဖွင့်ရန် — TradingView", "📈 Open Chart — TradingView"))
    st.link_button("📈 TradingView", f"https://www.tradingview.com/chart/?symbol={tv_sym}")

@st.cache_data(ttl=300)
def fetch_klines(symbol, interval, limit=250):
    """Futures klines -> list of
    (o, h, l, c, close_ms, quote_volume) or None."""
    for base in ("https://data-api.binance.vision", "https://www.binance.com"):
        try:
            r = requests.get(f"{base}/fapi/v1/klines?symbol={symbol}&interval={interval}&limit={limit}", timeout=10)
            data = r.json()
            if isinstance(data, list) and len(data) > 5:
                return [(float(k[1]), float(k[2]), float(k[3]), float(k[4]),
                         int(k[6]), float(k[7])) for k in data]
        except Exception:
            continue
    return None

def closed_candles(klines):
    now_ms = int(datetime.now(ZoneInfo("UTC")).timestamp() * 1000)
    return [k for k in klines if k[4] <= now_ms]

@st.cache_data(ttl=300)
def fetch_fx_klines(pair, interval):
    """Yahoo Finance OHLC -> list of
    (o, h, l, c, close_ms, quote_volume=None) or None.
    Forex volume is not reliable, so volume warnings are Binance-only.
    1d: 2y daily bars. 4h: 1h bars resampled to 4h."""
    try:
        sym = FX_YAHOO[pair]
        if interval == "1d":
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d"
        else:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=60d&interval=60m"
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        res = r.json()["chart"]["result"][0]
        ts = res["timestamp"]
        q = res["indicators"]["quote"][0]
        rows = []
        for i in range(len(ts)):
            o, h, l, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
            if None in (o, h, l, c):
                continue
            rows.append([ts[i], float(o), float(h), float(l), float(c)])
        if interval == "4h":
            df = pd.DataFrame(rows, columns=["ts", "o", "h", "l", "c"])
            df["dt"] = pd.to_datetime(df["ts"], unit="s", utc=True)
            df = df.set_index("dt").resample("4h").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
            rows = [[int(idx.timestamp()), float(rw["o"]), float(rw["h"]), float(rw["l"]), float(rw["c"])] for idx, rw in df.iterrows()]
        step_s = 86400 if interval == "1d" else (3600 if interval == "1h" else 14400)
        return [(o, h, l, c, (t + step_s) * 1000, None) for t, o, h, l, c in rows]
    except Exception:
        return None

def get_pair_klines(pair, interval, limit=250):
    """Route to Binance (crypto) or Yahoo (Forex)."""
    if pair in FX_PAIRS:
        return fetch_fx_klines(pair, interval)
    return fetch_klines(pair, interval)

def get_live_price(pair):
    """(price, change%) for Tab 6: Yahoo for Forex, Binance for crypto."""
    if pair in FX_PAIRS:
        return fetch_yahoo(FX_YAHOO[pair])
    return fetch_binance_ticker(pair)

def sma(values, n):
    if len(values) < n:
        return None
    return sum(values[-n:]) / n

def rsi_wilder(closes, period=14):
    """RSI (Wilder smoothing) from a list of closes, or None."""
    if len(closes) < period + 1:
        return None
    gains, losses = [], []
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        gains.append(max(d, 0))
        losses.append(max(-d, 0))
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    if avg_loss == 0:
        return 100.0
    return 100 - 100 / (1 + avg_gain / avg_loss)

def detect_patterns(closed):
    """Last closed candle: pattern names among Hammer, Shooting Star,
    Bullish Engulfing, Bearish Engulfing (same rules as the hourly watch)."""
    if len(closed) < 2:
        return []
    o, h, l, c = closed[-1][:4]
    po, ph, pl, pc = closed[-2][:4]
    body = abs(c - o)
    lower = min(o, c) - l
    upper = h - max(o, c)
    rng = h - l
    out = []
    is_doji = rng > 0 and body <= 0.05 * rng
    if (lower >= 2 * body and upper <= body) or (is_doji and lower >= 0.6 * rng and upper <= 0.15 * rng):
        out.append("Hammer")
    if (upper >= 2 * body and lower <= body) or (is_doji and upper >= 0.6 * rng and lower <= 0.15 * rng):
        out.append("Shooting Star")
    if pc < po and c > o and o <= pc and c >= po:
        out.append("Bullish Engulfing")
    if pc > po and c < o and o >= pc and c <= po:
        out.append("Bearish Engulfing")
    return out

def fmt_p(p):
    p = float(p)
    if p >= 10000:
        return f"${p:,.0f}"
    if p >= 100:
        return f"${p:,.2f}"
    if p >= 1:
        return f"${p:,.2f}"
    return f"${p:,.4f}"

# ==========================================
# Rule illustrations (Tab 1) — one small code-drawn SVG diagram per
# rule bullet, beside the bullet on wide screens / below it on phones
# (Streamlit columns stack). Diagrams are sample scenes only: they are
# not live prices and not entry advice. Labels switch with the app
# language; technical terms stay in English in both languages.
# ==========================================
from html import escape as _esc

_RBG, _RFG, _RGR, _RRD = "#0e1117", "#e6edf3", "#26a69a", "#ef5350"
_RBL, _RYL, _RGY = "#42a5f5", "#ffca28", "#8b949e"

def _ry(p):
    """Price level 0..10 -> SVG y (higher price = higher on screen)."""
    return 168 - 15 * p

def _rt(x, y, s, color=_RFG, size=11, anchor="middle", weight="bold"):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}" '
            f'font-family="Noto Sans Myanmar, Myanmar Text, sans-serif">{_esc(str(s))}</text>')

def _rc(x, o, h, l, c, w=15):
    col = _RGR if c >= o else _RRD
    top, bot = _ry(max(o, c)), _ry(min(o, c))
    return (f'<line x1="{x}" y1="{_ry(h)}" x2="{x}" y2="{_ry(l)}" stroke="{col}" stroke-width="2.4"/>'
            f'<rect x="{x - w / 2}" y="{top}" width="{w}" height="{max(bot - top, 2.5)}" fill="{col}"/>')

def _rcs(data, x0=42, step=34, w=15):
    return "".join(_rc(x0 + i * step, *d, w=w) for i, d in enumerate(data))

def _rline(pts, color=_RFG, width=2.4, dash=""):
    p = " ".join(f"{x},{_ry(v)}" for x, v in pts)
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="{width}"{d}/>'

def _rdots(pts, color=_RFG):
    return "".join(f'<circle cx="{x}" cy="{_ry(v)}" r="3.2" fill="{color}"/>' for x, v in pts)

def _rzone(p1, p2, color, label="", lx=170, x1=14, x2=326, opacity=0.22):
    y1, y2 = _ry(max(p1, p2)), _ry(min(p1, p2))
    s = (f'<rect x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" '
         f'fill="{color}" fill-opacity="{opacity}"/>')
    if label:
        s += _rt(lx, y1 - 4, label, color, 10.5)
    return s

def _rhline(p, color=_RYL, dash="6 4", x1=14, x2=326, width=1.8):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1}" y1="{_ry(p)}" x2="{x2}" y2="{_ry(p)}" '
            f'stroke="{color}" stroke-width="{width}"{d}/>')

def _rarrow(x1, p1, x2, p2, color=_RYL, width=2.6):
    import math
    y1, y2 = _ry(p1), _ry(p2)
    ang = math.atan2(y2 - y1, x2 - x1)
    hx = x2 - 10 * math.cos(ang - 0.45); hy = y2 - 10 * math.sin(ang - 0.45)
    hx2 = x2 - 10 * math.cos(ang + 0.45); hy2 = y2 - 10 * math.sin(ang + 0.45)
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>'
            f'<polyline points="{hx},{hy} {x2},{y2} {hx2},{hy2}" fill="none" '
            f'stroke="{color}" stroke-width="{width}"/>')

def _rx(x, p, s=11):
    y = _ry(p)
    return (f'<line x1="{x-s}" y1="{y-s}" x2="{x+s}" y2="{y+s}" stroke="{_RRD}" stroke-width="3.4"/>'
            f'<line x1="{x-s}" y1="{y+s}" x2="{x+s}" y2="{y-s}" stroke="{_RRD}" stroke-width="3.4"/>')

def _rcheck(x, p, s=12):
    y = _ry(p)
    return (f'<polyline points="{x-s},{y} {x-s/3},{y+s*0.8} {x+s},{y-s}" fill="none" '
            f'stroke="{_RGR}" stroke-width="3.6"/>')

def _rbox(x, y, w, h, label, color=_RBL, size=12, fill_opacity=0.16):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{color}" '
            f'fill-opacity="{fill_opacity}" stroke="{color}" stroke-width="1.8"/>'
            + _rt(x + w / 2, y + h / 2 + 4.5, label, _RFG, size))

def _rclock(x, p, r=15):
    y = _ry(p)
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{_RYL}" stroke-width="2.6"/>'
            f'<polyline points="{x},{y} {x},{y-r+4} {x},{y} {x+r-5},{y+3}" fill="none" '
            f'stroke="{_RYL}" stroke-width="2.4"/>')

def _rsvg(title, inner):
    grid = "".join(
        f'<line x1="14" y1="{_ry(p)}" x2="326" y2="{_ry(p)}" stroke="{_RGY}" '
        f'stroke-opacity="0.14" stroke-width="1"/>' for p in (2, 4, 6, 8))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 340 190" '
            'width="100%" role="img">'
            f'<rect x="0" y="0" width="340" height="190" rx="10" fill="{_RBG}"/>'
            + grid + _rt(16, 20, title, _RFG, 12.5, anchor="start") + inner + "</svg>")

def _rl(mm, mm_text, en_text):
    return mm_text if mm else en_text

# ---- shared scenes -------------------------------------------------
def _sc_ma200(mm):
    s = _rline([(20, 4.6), (160, 5.4)], _RBL, 3)
    s += _rcs([(6.2,6.7,5.9,6.5),(6.5,7.1,6.3,6.9),(6.9,7.5,6.7,7.3)], x0=48, step=38)
    s += _rt(90, _ry(8.15), "MA200 " + _rl(mm, "အပေါ် = Long", "above = Long"), _RGR, 11)
    s += f'<line x1="170" y1="34" x2="170" y2="172" stroke="{_RGY}" stroke-opacity="0.5" stroke-dasharray="4 4"/>'
    s += _rline([(180, 5.4), (320, 4.6)], _RBL, 3)
    s += _rcs([(3.8,4.1,3.2,3.4),(3.4,3.7,2.7,2.9),(2.9,3.2,2.2,2.4)], x0=212, step=38)
    s += _rt(250, _ry(8.15), "MA200 " + _rl(mm, "အောက် = Short", "below = Short"), _RRD, 11)
    return _rsvg("MA200 Trend Bias", s)

def _sc_sr_ahead(mm, short=False):
    s = _rzone(7.4, 8.1, _RRD, "Resistance", lx=258)
    s += _rcs([(3.4,3.9,3.1,3.7),(3.7,4.4,3.5,4.2),(4.2,4.9,4.0,4.7)], x0=52, step=40)
    s += _rarrow(168, 4.8, 238, 7.15, _RYL)
    s += _rx(258, 7.75)
    s += _rhline(9.2, _RGR, dash="6 4", x1=190, x2=322)
    s += _rt(256, _ry(9.55), "Target", _RGR, 11)
    s += _rt(120, _ry(1.55), _rl(mm, "S/R ပိတ်နေရင် မဝင်ပါနဲ့", "S/R ahead = do not enter"), _RRD, 11.5)
    return _rsvg(_rl(mm, "ရှေ့မှာ S/R ပိတ်နေခြင်း", "S/R Blocking the Target"), s)

def _sc_hammer(mm):
    s = _rzone(1.7, 2.3, _RGR, "Support", lx=64)
    s += _rcs([(8.4,8.6,7.5,7.7),(7.7,7.9,6.7,6.9),(6.9,7.1,5.8,6.0),
               (6.0,6.2,5.0,5.2),(4.4,5.7,2.05,5.5),(5.5,6.3,5.4,6.15)], x0=44, step=40, w=18)
    s += _rarrow(252, 7.8, 208, 2.5)
    s += _rt(268, _ry(8.35), _rl(mm, "အောက်မြီး >= Body ၂ ဆ", "lower wick >= 2× body"), _RYL, 10.5)
    s += _rhline(1.75, _RRD, x1=150, x2=310)
    s += _rt(292, _ry(2.05), "SL", _RRD, 11)
    return _rsvg("Hammer", s)

def _sc_shooting(mm):
    s = _rzone(7.7, 8.3, _RRD, "Resistance", lx=78)
    s += _rcs([(1.8,2.7,1.6,2.5),(2.5,3.4,2.3,3.2),(3.2,4.1,3.0,3.9),
               (3.9,4.8,3.7,4.6),(5.5,7.95,4.2,4.4),(4.4,4.6,3.6,3.8)], x0=44, step=40, w=18)
    s += _rarrow(252, 2.4, 208, 7.5)
    s += _rt(268, _ry(1.75), _rl(mm, "အပေါ်မြီး >= Body ၂ ဆ", "upper wick >= 2× body"), _RYL, 10.5)
    s += _rhline(8.25, _RRD, x1=150, x2=310)
    s += _rt(292, _ry(8.72), "SL", _RRD, 11)
    return _rsvg("Shooting Star", s)

def _sc_engulf(mm, bullish=True):
    if bullish:
        data = [(8.2,8.45,6.9,7.15),(7.15,7.4,5.9,6.15),(6.15,6.4,4.9,5.15),
                (5.15,5.4,3.9,4.15),(4.05,5.65,3.9,5.5),(5.5,6.9,5.35,6.7)]
        title, lab = "Bullish Engulfing", _rl(mm, "အစိမ်း Body က အနီကို အပြည့်ငုံ", "green body engulfs red body")
        ax_, ap = 244, 5.5
    else:
        data = [(1.9,3.2,1.7,3.0),(3.0,4.3,2.85,4.1),(4.1,5.4,3.95,5.2),
                (5.2,6.5,5.05,6.3),(6.4,6.55,5.0,5.15),(5.15,5.3,3.9,4.05)]
        title, lab = "Bearish Engulfing", _rl(mm, "အနီ Body က အစိမ်းကို အပြည့်ငုံ", "red body engulfs green body")
        ax_, ap = 244, 5.15
    s = _rcs(data, x0=48, step=42, w=20)
    s += _rarrow(300, 8.6 if bullish else 8.6, ax_, ap + 0.25)
    s += _rt(238, _ry(9.15), lab, _RYL, 10)
    return _rsvg(title, s)

def _sc_ob(mm, bullish=True):
    if bullish:
        s = _rzone(2.2, 3.7, _RBL, "Bullish OB", lx=58)
        s += _rcs([(6.4,6.6,5.5,5.7),(5.7,5.9,4.7,4.9),(4.9,5.1,3.8,4.0),
                   (4.0,4.15,2.45,2.65),(2.65,5.4,2.55,5.25),(5.25,6.8,5.15,6.6),
                   (6.6,6.8,3.35,3.6),(3.6,5.2,3.5,5.0)], x0=40, step=36)
        s += _rt(232, _ry(8.6), _rl(mm, "အတက်မစခင် နောက်ဆုံး အကျ", "last down candle before move up"), _RYL, 10)
        s += _rarrow(170, 8.15, 148, 4.3)
        s += _rt(272, _ry(2.0), _rl(mm, "ပြန်လာထိ = ဝယ်ရန် Zone", "return = buy zone"), _RGR, 10)
        return _rsvg("Bullish Order Block", s)
    s = _rzone(6.3, 7.8, _RBL, "Bearish OB", lx=58)
    s += _rcs([(3.6,4.5,3.4,4.3),(4.3,5.2,4.1,5.0),(5.0,5.9,4.8,5.7),
               (5.7,7.55,5.55,7.35),(7.35,7.45,4.6,4.75),(4.75,4.85,3.2,3.4),
               (3.4,6.65,3.3,6.4),(6.4,6.5,4.9,5.05)], x0=40, step=36)
    s += _rt(232, _ry(9.3), _rl(mm, "အကျမစခင် နောက်ဆုံး အတက်", "last up candle before move down"), _RYL, 10)
    s += _rarrow(170, 8.85, 148, 5.9)
    s += _rt(272, _ry(8.25), _rl(mm, "ပြန်လာထိ = ရောင်းရန် Zone", "return = sell zone"), _RRD, 10)
    return _rsvg("Bearish Order Block", s)

def _sc_ob_fvg(mm):
    s = _rzone(2.2, 3.7, _RBL, "OB", lx=34)
    s += _rzone(3.85, 4.55, _RYL, "FVG", lx=34, opacity=0.3)
    s += _rcs([(6.2,6.4,5.3,5.5),(5.5,5.7,4.5,4.7),(4.7,4.85,3.7,3.9),
               (3.9,4.05,2.45,2.65),(2.65,5.6,2.55,5.45),(5.45,7.0,5.35,6.85),
               (6.85,7.0,4.05,4.3),(4.3,6.0,4.2,5.8)], x0=52, step=36)
    s += _rt(232, _ry(8.7), _rl(mm, "OB + FVG ပေါင်းတဲ့နေရာ", "OB + FVG together"), _RYL, 11)
    s += _rt(232, _ry(7.95), _rl(mm, "= Entry Zone အကောင်းဆုံး", "= best entry zone"), _RGR, 11)
    s += _rarrow(252, 7.45, 262, 4.7)
    return _rsvg("OB + FVG", s)

def _sc_sweep(mm):
    s = _rhline(7.6, _RYL, x1=30, x2=300)
    s += _rt(96, _ry(8.05), "Equal Highs / SL", _RYL, 11)
    s += _rcs([(6.1,7.6,5.9,7.35),(6.5,7.6,6.3,7.35),(6.6,8.55,6.45,6.1),
               (6.1,6.3,4.9,5.1),(5.1,5.3,3.9,4.1)], x0=62, step=44, w=18)
    s += _rarrow(196, 8.9, 150, 8.35)
    s += _rt(248, _ry(9.25), _rl(mm, "မြီးနဲ့ ဖောက်ယူ", "wick grabs SL"), _RYL, 11)
    s += _rt(262, _ry(5.9), _rl(mm, "Body ပြန်ဝင် -> အကျ", "body back in -> down"), _RRD, 11)
    s += _rarrow(282, 5.35, 282, 3.6, _RRD)
    return _rsvg("Liquidity Sweep", s)

def _sc_choch(mm):
    pts = [(36,2.2),(84,5.4),(124,3.8),(172,6.8),(212,5.2),(260,8.4),(300,6.4)]
    s = _rline(pts) + _rdots(pts)
    for lab, x, p in [("HH",84,5.9),("HL",124,3.25),("HH",172,7.3),("HL",212,4.65),("HH = BOS",260,8.95)]:
        s += _rt(x, _ry(p), lab, _RGR, 10.5)
    s += _rhline(6.4, _RYL, x1=250, x2=326)
    s += _rline([(300,6.4),(322,4.7)], _RRD, 3)
    s += _rt(272, _ry(3.55), _rl(mm, "HL အောက် ပိတ် = CHOCH", "close below HL = CHOCH"), _RRD, 10.5)
    return _rsvg("CHOCH", s)

def _sc_premium(mm, mode="map"):
    s = _rzone(5.0, 9.3, _RRD, "", opacity=0.16)
    s += _rzone(0.9, 5.0, _RGR, "", opacity=0.16)
    s += _rhline(5.0, _RYL, dash="", width=2.4)
    s += _rt(170, _ry(8.55), "Premium — " + _rl(mm, "ဈေးကြီး (ရောင်းရန်)", "expensive (sell)"), _RRD, 12)
    s += _rt(170, _ry(5.45), "Equilibrium 50%", _RYL, 11)
    s += _rt(170, _ry(2.1), "Discount — " + _rl(mm, "ဈေးပေါ (ဝယ်ရန်)", "cheap (buy)"), _RGR, 12)
    if mode == "rule":
        s += _rx(62, 7.1); s += _rt(112, _ry(7.1), _rl(mm, "မဝယ်ပါနဲ့", "never buy"), _RRD, 11, anchor="start")
        s += _rx(62, 3.4); s += _rt(112, _ry(3.4), _rl(mm, "မရောင်းပါနဲ့", "never sell"), _RRD, 11, anchor="start")
        s += _rcheck(262, 7.1); s += _rcheck(262, 3.4)
    return _rsvg("Premium / Discount", s)

def _sc_timeline(mm, mode="killzone"):
    # x axis = Yangon time 05:30 .. 22:00 mapped to 24..316
    def tx(h):
        return 24 + (h - 5.5) / 16.5 * 292
    s = f'<line x1="24" y1="105" x2="316" y2="105" stroke="{_RGY}" stroke-width="2.4"/>'
    for h, lab in [(5.5,"05:30"),(13.5,"13:30"),(18.5,"18:30"),(21.5,"21:30")]:
        s += f'<line x1="{tx(h)}" y1="98" x2="{tx(h)}" y2="112" stroke="{_RGY}" stroke-width="2"/>'
        s += _rt(tx(h), 130, lab, _RGY, 10)
    s += _rbox(tx(5.5), 58, tx(13.5)-tx(5.5), 34, "Asia", _RGY, 11)
    s += _rbox(tx(13.5), 58, tx(16.5)-tx(13.5), 34, "London", _RBL, 10.5)
    s += _rbox(tx(18.5), 58, tx(21.5)-tx(18.5), 34, "New York", _RYL, 10.5)
    if mode == "killzone":
        s += _rt(170, 152, _rl(mm, "ဆောင်း 13:30–16:30 / 18:30–21:30 - နွေ ၁ နာရီ စော",
                               "winter 13:30–16:30 / 18:30–21:30 - summer 1h earlier"), _RYL, 10)
        s += _rt(170, 170, _rl(mm, "Volatility အများဆုံး အချိန်", "most volatile times"), _RFG, 10.5)
    elif mode == "entries":
        s += _rx(tx(9.5), 3.1); s += _rcheck(tx(15), 3.1); s += _rcheck(tx(20), 3.1)
        s += _rt(170, 168, _rl(mm, "Killzone မှာ Entry ရှာပါ", "look for entries in killzones"), _RGR, 11)
    else:  # news
        s += _rt(tx(15), 44, "CPI / FOMC / NFP", _RRD, 11)
        s += _rx(tx(15), 3.1); s += _rx(tx(20), 3.1)
        s += _rt(170, 168, _rl(mm, "သတင်းကြီးချိန် မဝင်ပါနဲ့", "no entry around big news"), _RRD, 11.5)
    return _rsvg("Session / Killzone (Yangon)", s)

# ---- individual scenes ---------------------------------------------
def _d(mm, key):
    L = lambda a, b: _rl(mm, a, b)
    if key == "pa_trend": return _sc_ma200(mm)
    if key == "pa_tf":
        s = _rbox(18, 62, 88, 52, "D1", _RBL, 17) + _rbox(126, 62, 88, 52, "H4", _RYL, 17) + _rbox(234, 62, 88, 52, "H1", _RGR, 17)
        s += _rarrow(108, 5.15, 124, 5.15); s += _rarrow(216, 5.15, 232, 5.15)
        s += _rt(62, 140, L("Direction", "Direction"), _RBL, 11)
        s += _rt(170, 140, "Setup", _RYL, 11)
        s += _rt(278, 140, "Entry Timing", _RGR, 11)
        s += _rt(170, 166, L("အကြီးကနေ အသေးသို့", "big timeframe to small"), _RGY, 10.5)
        return _rsvg("D1 -> H4 -> H1", s)
    if key == "pa_sr_entry":
        s = _rzone(7.6, 8.2, _RRD, "Resistance", lx=58) + _rzone(1.8, 2.4, _RGR, "Support", lx=292)
        s += _rcs([(3.1,3.3,2.0,2.6),(2.6,4.1,2.5,3.9)], x0=70, step=42, w=20)
        s += _rarrow(132, 2.4, 132, 5.9, _RGR); s += _rt(132, _ry(6.35), "Long", _RGR, 11)
        s += _rt(91, _ry(1.35), L("Support မှာ Long", "Long at support"), _RGR, 10.5)
        s += _rcs([(6.7,8.0,6.5,7.7),(7.7,7.9,6.1,6.3)], x0=216, step=42, w=20)
        s += _rarrow(278, 7.6, 278, 4.3, _RRD); s += _rt(278, _ry(3.85), "Short", _RRD, 11)
        s += _rt(237, _ry(8.75), L("Resistance မှာ Short", "Short at resistance"), _RRD, 10.5)
        s += _rx(182, 5.0); s += _rt(182, _ry(4.15), L("အလယ် မဝင်ပါနဲ့", "never mid-range"), _RRD, 10.5)
        return _rsvg(L("S/R နားမှာပဲ ဝင်ပါ", "Enter Only Near S/R"), s)
    if key == "pa_close":
        s = _rc(80, 4.0, 7.6, 3.8, 6.2, w=26)
        s += f'<rect x="67" y="{_ry(7.6)}" width="26" height="{_ry(3.8)-_ry(7.6)}" fill="none" stroke="{_RYL}" stroke-width="2" stroke-dasharray="5 4"/>'
        s += _rclock(80, 8.85)
        s += _rt(80, _ry(1.7), L("မပိတ်သေး = မဝင်ပါနဲ့", "forming = do not enter"), _RRD, 11)
        s += _rx(132, 5.2)
        s += _rcs([(3.6,3.9,2.9,3.1),(3.1,6.0,2.95,5.85),(5.85,6.9,5.7,6.7)], x0=196, step=42, w=20)
        s += _rcheck(282, 8.5)
        s += _rt(238, _ry(1.7), L("ပိတ်ပြီးမှ ဝင်ပါ", "enter after the close"), _RGR, 11)
        return _rsvg(L("Candle ပိတ်ပြီးမှ", "Wait for the Close"), s)
    if key == "pa_confluence":
        s = _rzone(1.9, 2.5, _RGR, "Support", lx=44)
        s += _rcs([(5.4,5.6,4.5,4.7),(4.7,4.9,3.8,4.0),(3.3,4.15,2.25,3.95),(3.95,5.1,3.85,4.9)], x0=44, step=38, w=18)
        s += _rcheck(150, 7.6); s += _rt(92, _ry(8.6), L("Pattern + S/R = အားကောင်း", "Pattern + S/R = strong"), _RGR, 10.5)
        s += f'<line x1="196" y1="34" x2="196" y2="172" stroke="{_RGY}" stroke-opacity="0.5" stroke-dasharray="4 4"/>'
        s += _rcs([(4.5,5.35,2.9,5.1)], x0=248, step=38, w=18)
        s += _rt(262, _ry(8.6), L("Pattern တစ်ခုတည်း", "pattern alone"), _RGY, 10.5)
        s += _rt(262, _ry(7.85), L("= အားနည်း", "= weak"), _RRD, 11)
        return _rsvg("Confluence", s)
    if key == "pa_sl":
        s = _rcs([(6.4,6.6,5.5,5.7),(5.7,5.9,4.8,5.0),(4.3,5.15,2.7,4.95),(4.95,6.1,4.85,5.9)], x0=56, step=44, w=18)
        s += _rhline(2.45, _RRD, x1=30, x2=230); s += _rt(244, _ry(2.45), "SL", _RRD, 12, anchor="start")
        s += _rt(150, _ry(1.55), L("Pattern Low အောက် SL ထားပါ", "SL below the pattern low"), _RRD, 10.5)
        s += _rbox(238, 44, 86, 44, "Risk 1–2%", _RYL, 12)
        s += _rt(150, _ry(8.7), L("High အပေါ်မှာလည်း အလားတူ (Short)", "mirror above the high (short)"), _RGY, 10)
        return _rsvg("Stop Loss + Risk", s)
    if key == "pa_sr_ahead": return _sc_sr_ahead(mm)
    if key == "pa_bias":
        s = _rbox(24, 52, 118, 46, "D1  up", _RGR, 16) + _rbox(198, 52, 118, 46, "H4  down", _RRD, 16)
        s += _rclock(170, 3.4); s += _rt(170, _ry(1.75), L("ကွဲနေရင် စောင့်ပါ", "disagree = wait"), _RYL, 12)
        s += _rt(170, 42, L("Bias ကွဲနေခြင်း", "bias disagreement"), _RGY, 10.5)
        return _rsvg("D1 vs H4 Bias", s)
    if key == "sr_what":
        pts = [(36,3.0),(84,7.2),(128,4.4),(176,7.2),(220,4.6),(268,7.2),(308,5.4)]
        s = _rhline(7.2, _RRD, x1=40, x2=312) + _rhline(4.5, _RGR, x1=90, x2=270)
        s += _rline(pts) + _rdots(pts)
        s += _rt(176, _ry(8.15), L("Swing High / ထိခဲ့တဲ့နေရာ", "swing highs / touched level"), _RRD, 10.5)
        s += _rt(180, _ry(3.55), L("Swing Low", "swing lows"), _RGR, 10.5)
        s += _rt(180, _ry(1.5), L("Round Number ဥပမာ $60,000", "round number e.g. $60,000"), _RYL, 10.5)
        return _rsvg("Support & Resistance", s)
    if key == "sr_zone":
        s = _rzone(5.6, 6.9, _RRD, "", opacity=0.25)
        s += _rcs([(3.4,6.15,3.2,5.9),(4.4,6.7,4.2,6.45),(3.9,6.35,3.7,6.1),(4.9,6.85,4.7,6.6)], x0=64, step=52, w=20)
        s += _rt(170, _ry(7.7), L("Zone (အကျယ်ရှိ) နဲ့ ဆွဲပါ", "draw a zone with width"), _RRD, 11.5)
        s += _rt(170, _ry(2.2), L("Zone အကျယ် ~ ဈေး 0.5–1% (ATR 10–25%)", "width ~ 0.5–1% of price (10–25% ATR)"), _RYL, 10)
        s += _rx(300, 8.8); s += _rt(262, _ry(8.8), L("မျဉ်းတိတိ မဟုတ်", "not an exact line"), _RRD, 10, anchor="end")
        return _rsvg(L("Zone နဲ့ ဆွဲပါ", "Draw Zones, Not Lines"), s)
    if key == "sr_touches":
        s = _rzone(6.8, 7.4, _RRD, "Resistance", lx=282)
        pts = [(30,4.6),(66,7.1),(100,5.2),(136,7.1),(170,5.4),(206,7.1),(240,5.6),(282,8.6),(314,9.2)]
        s += _rline(pts) + _rdots(pts)
        for x, lab in [(66,"1"),(136,"2"),(206,"3+")]:
            s += _rt(x, _ry(7.95), lab, _RYL, 12)
        s += _rt(150, _ry(2.6), L("ထိလေ အားကောင်း - ထိများလေ ဖောက်နိုင်", "more touches = stronger, then likelier to break"), _RYL, 10)
        s += _rarrow(252, 6.2, 292, 8.5, _RGR)
        return _rsvg(L("ထိတဲ့အကြိမ်ရေ", "Number of Touches"), s)
    if key == "sr_tf":
        for i, (lab, hgt, col) in enumerate([("D1 S/R", 92, _RGR), ("H4 S/R", 62, _RYL), ("H1 S/R", 36, _RGY)]):
            x = 52 + i * 96
            s = s if i else ""
            s += f'<rect x="{x}" y="{150-hgt}" width="64" height="{hgt}" fill="{col}" fill-opacity="0.75"/>'
            s += _rt(x + 32, 168, lab, _RFG, 11.5)
        s += _rt(170, 40, "D1 > H4 > H1", _RYL, 14)
        return _rsvg(L("Timeframe ကြီးလေ အားကောင်းလေ", "Bigger Timeframe = Stronger"), s)
    if key == "sr_role":
        s = _rzone(5.4, 6.0, _RRD, "", opacity=0.22)
        pts = [(30,3.4),(70,5.7),(108,4.0),(146,5.7),(184,8.2),(222,5.95),(262,8.6),(306,9.1)]
        s += _rline(pts) + _rdots(pts)
        s += _rt(96, _ry(6.85), "Resistance", _RRD, 11)
        s += _rt(252, _ry(4.55), L("ဖောက်ပြီး Retest = Support", "break + retest = support"), _RGR, 10.5)
        s += _rt(170, _ry(1.7), L("Support ဖောက်ကျရင် Resistance ဖြစ်သွား (ပြောင်းပြန်)", "broken support becomes resistance (mirror)"), _RGY, 10)
        return _rsvg("Role Reversal", s)
    if key == "sr_break":
        s = _rzone(6.4, 7.0, _RRD, "Resistance", lx=92)
        s += _rcs([(4.4,8.3,4.25,5.1),(5.1,5.35,4.5,4.7)], x0=66, step=46, w=20)
        s += _rx(122, 8.55); s += _rt(72, _ry(8.55), L("မြီးပဲ = Fakeout", "wick only = fakeout"), _RRD, 10)
        s += f'<line x1="176" y1="34" x2="176" y2="172" stroke="{_RGY}" stroke-opacity="0.5" stroke-dasharray="4 4"/>'
        s += _rcs([(5.2,7.9,5.05,7.65),(7.65,8.5,7.45,8.3)], x0=224, step=46, w=20)
        s += _rcheck(292, 9.0)
        s += _rt(252, _ry(3.4), L("အပေါ်မှာ ပိတ်မှ ဖောက်တာ", "close beyond = real break"), _RGR, 10.5)
        return _rsvg(L("Break အတည်ပြုချက်", "Confirm the Break"), s)
    if key == "sr_fresh":
        s = _rzone(6.6, 7.3, _RRD, "", x1=18, x2=158, opacity=0.4)
        s += _rt(88, _ry(8.0), L("Fresh Zone", "fresh zone"), _RGR, 11.5)
        s += _rt(88, _ry(5.7), L("Order ကျန်သေး = အားကောင်း", "orders left = strong"), _RGR, 10)
        s += _rcheck(88, 4.3)
        s += _rzone(6.6, 7.3, _RRD, "", x1=186, x2=326, opacity=0.1)
        s += _rt(256, _ry(8.0), L("ထိပြီးသား Zone", "much-tested zone"), _RGY, 11.5)
        s += _rt(256, _ry(3.3), L("အားနည်းလာ", "gets weaker"), _RRD, 10.5)
        pts = [(196,4.4),(226,6.95),(252,4.8),(280,6.95),(308,5.2)]
        s += _rline(pts, _RGY, 2) + _rdots(pts, _RGY)
        return _rsvg(L("Fresh Zone အကောင်းဆုံး", "Fresh Zones Are Best"), s)
    if key == "sr_ahead": return _sc_sr_ahead(mm, short=True)
    if key == "ma_bias": return _sc_ma200(mm)
    if key == "ma_order":
        s = _rline([(24,7.0),(150,8.4)], _RGR, 3) + _rline([(24,5.8),(150,7.2)], _RYL, 3) + _rline([(24,4.6),(150,6.0)], _RBL, 3)
        s += _rt(92, _ry(9.3), "MA20>MA50>MA200", _RGR, 10.5)
        s += _rt(88, _ry(4.35), L("Uptrend အားကောင်း", "strong uptrend"), _RGR, 10.5)
        s += f'<line x1="176" y1="34" x2="176" y2="172" stroke="{_RGY}" stroke-opacity="0.5" stroke-dasharray="4 4"/>'
        s += _rline([(196,2.6),(318,1.4)], _RGR, 3) + _rline([(196,3.8),(318,2.6)], _RYL, 3) + _rline([(196,5.0),(318,3.8)], _RBL, 3)
        s += _rt(262, _ry(9.3), "MA20<MA50<MA200", _RRD, 10.5)
        s += _rt(258, _ry(7.6), L("Downtrend အားကောင်း", "strong downtrend"), _RRD, 10.5)
        s += _rt(258, _ry(6.55), L("ရောထွေးရင် Range", "tangled = range"), _RGY, 10)
        return _rsvg("MA Order", s)
    if key == "ma_slope":
        s = _rline([(24,3.4),(104,7.6)], _RGR, 3.4) + _rt(64, _ry(8.5), L("တက် = Uptrend", "rising = up"), _RGR, 10.5)
        s += _rline([(128,7.6),(208,3.4)], _RRD, 3.4) + _rt(168, _ry(8.5), L("ကျ = Downtrend", "falling = down"), _RRD, 10.5)
        s += _rline([(232,5.5),(318,5.5)], _RGY, 3.4) + _rt(275, _ry(8.5), L("ပြား = Range", "flat = range"), _RGY, 10.5)
        s += _rt(170, _ry(1.7), L("Slope ပြားရင် MA Signal မယုံပါနဲ့", "flat slope = do not trust MA signals"), _RYL, 10.5)
        return _rsvg("MA Slope", s)
    if key == "ma_dynamic":
        s = _rline([(20,4.2),(320,7.4)], _RBL, 3)
        s += _rt(52, _ry(3.4), "MA20/50", _RBL, 11)
        s += _rcs([(7.6,7.9,6.9,7.15),(7.15,7.35,6.35,6.55),(6.55,7.5,6.45,7.3),(7.3,8.4,7.2,8.2)], x0=92, step=44)
        s += _rarrow(226, 8.7, 180, 6.75, _RGR)
        s += _rt(252, _ry(9.15), L("MA မှာ ရပ်ပြီး ပြန်တက်", "dip to MA, bounce"), _RGR, 10.5)
        s += _rcs([(7.9,8.1,6.6,6.8)], x0=292, step=44)
        s += _rx(292, 5.6); s += _rt(284, _ry(4.65), L("အောက် ပိတ်ရင် အားနည်း", "close below = weak"), _RRD, 9)
        return _rsvg("MA = Dynamic S/R", s)
    if key == "ma_cross":
        s = _rline([(24,4.6),(150,6.8)], _RBL, 3) + _rline([(24,6.6),(84,5.6),(150,7.9)], _RYL, 3)
        s += _rt(88, _ry(9.1), "Golden Cross", _RGR, 11.5)
        s += _rt(88, _ry(3.6), "MA50 up MA200", _RYL, 10.5)
        s += f'<line x1="176" y1="34" x2="176" y2="172" stroke="{_RGY}" stroke-opacity="0.5" stroke-dasharray="4 4"/>'
        s += _rline([(196,6.8),(318,4.6)], _RBL, 3) + _rline([(196,4.4),(256,5.5),(318,3.2)], _RYL, 3)
        s += _rt(258, _ry(9.1), "Death Cross", _RRD, 11.5)
        s += _rt(258, _ry(2.15), "MA50 down MA200", _RYL, 10.5)
        s += _rt(170, _ry(0.95), L("နောက်ကျတဲ့ Signal — အတည်ပြုချက်သာ", "lagging — confirmation only"), _RGY, 10)
        return _rsvg("Golden / Death Cross", s)
    if key == "ma_stretched":
        s = _rline([(20,3.6),(320,5.0)], _RBL, 3) + _rt(58, _ry(2.8), "MA200", _RBL, 11)
        s += _rcs([(5.6,6.2,5.4,6.0),(6.0,6.9,5.9,6.7),(6.7,7.8,6.6,7.6),(7.6,8.9,7.5,8.7)], x0=92, step=44)
        s += _rarrow(252, 8.5, 282, 5.6, _RYL)
        s += _rt(216, _ry(9.55), L("MA နဲ့ အရမ်းဝေး", "stretched far from MA"), _RRD, 11)
        s += _rt(170, _ry(1.35), L("ပြန်ကျနိုင် (Mean Reversion) — လိုက်မဝင်ပါနဲ့", "can snap back — do not chase"), _RYL, 10.5)
        return _rsvg(L("ဈေး MA နဲ့ ဝေးနေခြင်း", "Too Far From the MA"), s)
    if key == "ma_sr":
        s = _rzone(3.9, 4.7, _RGR, "Support Zone", lx=92)
        s += _rline([(20,3.7),(320,5.6)], _RBL, 3) + _rt(292, _ry(6.05), "MA200", _RBL, 11)
        s += _rcs([(7.4,7.7,6.6,6.85),(6.85,7.05,5.9,6.1),(6.1,6.3,4.55,5.95),(5.95,7.2,5.85,7.0),(7.0,8.2,6.9,8.0)], x0=76, step=44)
        s += _rcheck(286, 8.9)
        s += _rt(180, _ry(9.35), L("MA200 + S/R = Confluence", "MA200 + S/R = confluence"), _RGR, 10.5)
        return _rsvg("MA + S/R Confluence", s)
    if key == "c_hammer": return _sc_hammer(mm)
    if key == "c_shooting": return _sc_shooting(mm)
    if key == "c_bull_engulf": return _sc_engulf(mm, True)
    if key == "c_bear_engulf": return _sc_engulf(mm, False)
    if key == "c_doji":
        s = _rcs([(6.8,7.0,5.9,6.1),(6.1,6.3,5.2,5.4)], x0=62, step=44)
        s += _rc(150, 5.05, 7.3, 2.8, 5.15, w=20)
        s += _rt(150, _ry(8.15), "Doji", _RYL, 13)
        s += _rt(150, _ry(1.85), L("Body သေး - မြီးနှစ်ဖက်ရှည် = မပြတ်သေး", "tiny body, long wicks = indecision"), _RYL, 10)
        s += _rx(212, 5.1)
        s += _rcs([(5.15,6.2,5.05,6.0)], x0=268, step=44, w=20)
        s += _rt(268, _ry(7.0), L("နောက် Candle စောင့်", "wait next candle"), _RGR, 10)
        return _rsvg("Doji", s)
    if key == "c_location":
        s = _rzone(2.0, 2.6, _RGR, "Support", lx=88)
        s += _rcs([(5.6,5.8,4.8,5.0),(5.0,5.25,2.35,4.95),(4.95,6.0,4.85,5.8)], x0=52, step=40)
        s += _rcheck(150, 7.8); s += _rt(92, _ry(8.75), L("Zone နား = အားကောင်း", "near zone = strong"), _RGR, 10.5)
        s += f'<line x1="196" y1="34" x2="196" y2="172" stroke="{_RGY}" stroke-opacity="0.5" stroke-dasharray="4 4"/>'
        s += _rcs([(5.4,5.65,3.1,5.35)], x0=256, step=40)
        s += _rx(256, 7.8); s += _rt(262, _ry(8.75), L("Range အလယ် = လျစ်လျူရှု", "mid-range = ignore"), _RRD, 10.5)
        return _rsvg(L("နေရာက အရေးအကြီးဆုံး", "Location Matters Most"), s)
    if key == "c_confirm":
        s = _rzone(2.2, 2.8, _RGR, "Support", lx=78)
        s += _rcs([(6.2,6.4,5.3,5.5),(5.5,5.75,2.55,5.45),(5.45,6.6,5.35,6.4),(6.4,7.5,6.3,7.3)], x0=58, step=46)
        for i, hgt in enumerate([16, 22, 34, 44]):
            x = 44 + i * 46
            s += f'<rect x="{x}" y="{172-hgt}" width="20" height="{hgt}" fill="{_RBL}" fill-opacity="0.55"/>'
        s += _rt(268, _ry(1.15), "Volume up", _RBL, 10)
        s += _rcheck(262, 8.6)
        s += _rt(238, _ry(9.45), L("ပိတ်ပြီး ဆက်သွား = အတည်ပြု", "close + follow-through = confirmed"), _RGR, 10)
        return _rsvg(L("အတည်ပြုချက်", "Confirmation"), s)
    if key == "c_wick":
        s = _rc(76, 6.0, 6.35, 2.6, 6.25, w=22)
        s += _rcheck(132, 7.4)
        s += _rt(88, _ry(8.5), L("မြီး >= Body ၂ ဆ = ကောင်း", "wick >= 2× body = good"), _RGR, 10.5)
        s += f'<line x1="182" y1="34" x2="182" y2="172" stroke="{_RGY}" stroke-opacity="0.5" stroke-dasharray="4 4"/>'
        s += _rc(238, 4.2, 6.9, 3.7, 6.6, w=22)
        s += _rx(300, 7.4)
        s += _rt(252, _ry(8.5), L("Body ကြီး မြီးသေး = Pattern မဟုတ်", "big body, small wick = no pattern"), _RRD, 9)
        return _rsvg(L("မြီးအချိုး စစ်ပါ", "Check the Wick Ratio"), s)
    if key == "c_tf":
        s = ""
        for i, (lab, hgt, col) in enumerate([("D1", 104, _RGR), ("H4", 70, _RYL), ("H1", 42, _RGY)]):
            x = 62 + i * 96
            s += _rc(x, 2.2, 2.2 + hgt / 15 + 0.5, 1.9, 2.2 + hgt / 15, w=26)
            s += _rt(x, 172, lab, _RFG, 12)
        s += _rt(170, 40, "D1 > H4 > H1", _RYL, 14)
        return _rsvg(L("Timeframe ကြီးလေ အားကောင်းလေ", "Bigger Timeframe = Stronger Pattern"), s)
    if key == "s_structure":
        pts = [(24,2.4),(62,5.6),(94,3.9),(132,7.0),(158,5.4)]
        s = _rline(pts, _RGR) + _rdots(pts, _RGR)
        s += _rt(92, _ry(8.6), "HH / HL", _RGR, 12); s += _rt(92, _ry(1.45), "Uptrend", _RGR, 11)
        s += f'<line x1="182" y1="34" x2="182" y2="172" stroke="{_RGY}" stroke-opacity="0.5" stroke-dasharray="4 4"/>'
        pts2 = [(196,8.2),(234,5.2),(266,6.9),(304,3.8),(326,5.2)]
        s += _rline(pts2, _RRD) + _rdots(pts2, _RRD)
        s += _rt(262, _ry(9.35), "LH / LL", _RRD, 12); s += _rt(262, _ry(1.45), "Downtrend", _RRD, 11)
        return _rsvg("Market Structure", s)
    if key == "s_bos":
        pts = [(30,2.4),(78,5.8),(118,4.2),(166,7.4),(206,5.8),(262,9.0)]
        s = _rline(pts) + _rdots(pts)
        s += _rhline(7.4, _RYL, x1=140, x2=300)
        s += _rarrow(232, 7.9, 258, 8.85, _RGR)
        s += _rt(238, _ry(9.7), L("HH အသစ် = BOS", "new HH = BOS"), _RGR, 11)
        s += _rt(150, _ry(1.5), L("Downtrend မှာ LL အသစ် = BOS (ပြောင်းပြန်)", "in downtrend, new LL = BOS (mirror)"), _RGY, 10)
        return _rsvg("BOS — Break of Structure", s)
    if key == "s_choch": return _sc_choch(mm)
    if key == "s_choch_alone":
        s = _rbox(20, 56, 132, 50, "CHOCH", _RYL, 15)
        s += _rx(86, 3.6); s += _rt(86, _ry(2.15), L("တစ်ခုတည်း မယူပါနဲ့", "never alone"), _RRD, 10.5)
        s += _rt(170, _ry(5.35), "+", _RFG, 20)
        s += _rbox(196, 40, 126, 34, "Sweep", _RBL, 12)
        s += _rbox(196, 82, 126, 34, "OB / FVG", _RGR, 12)
        s += _rcheck(259, 2.9)
        s += _rt(259, _ry(1.6), L("ပေါင်းအတည်ပြု", "confirm together"), _RGR, 10.5)
        return _rsvg(L("CHOCH အတည်ပြုချက်", "Confirm the CHOCH"), s)
    if key == "s_structure_tf":
        s = _rbox(16, 48, 96, 58, "D1", _RGR, 18) + _rbox(122, 58, 96, 48, "H4", _RYL, 16) + _rbox(228, 68, 96, 38, "H1", _RBL, 14)
        s += _rt(64, 132, L("Structure ဆွဲ", "draw structure"), _RGR, 10.5)
        s += _rt(170, 132, L("Structure ဆွဲ", "draw structure"), _RYL, 10.5)
        s += _rt(276, 132, L("အတည်ပြု", "confirm"), _RBL, 10.5)
        s += _rt(170, 162, L("Timeframe ကြီးတဲ့ Swing ပိုအရေးကြီး", "bigger-timeframe swings matter more"), _RGY, 10.5)
        return _rsvg("Structure by Timeframe", s)
    if key == "s_bos_close":
        s = _rhline(6.8, _RYL, x1=24, x2=160)
        s += _rcs([(4.6,8.2,4.45,5.3),(5.3,5.55,4.7,4.9)], x0=62, step=46, w=20)
        s += _rx(124, 8.7); s += _rt(70, _ry(8.7), L("မြီးပဲ = အတည်မယူ", "wick only = no"), _RRD, 10)
        s += f'<line x1="182" y1="34" x2="182" y2="172" stroke="{_RGY}" stroke-opacity="0.5" stroke-dasharray="4 4"/>'
        s += _rhline(6.8, _RYL, x1=196, x2=326)
        s += _rcs([(5.4,7.8,5.25,7.55),(7.55,8.4,7.35,8.2)], x0=232, step=46, w=20)
        s += _rcheck(300, 9.1)
        s += _rt(262, _ry(3.6), L("ပိတ်မှ BOS/CHOCH", "close beyond = BOS/CHOCH"), _RGR, 10.5)
        return _rsvg(L("BOS/CHOCH အတည်ပြုချက်", "Confirm BOS / CHOCH"), s)
    if key == "l_where":
        s = _rhline(7.8, _RYL, x1=30, x2=310) + _rhline(2.6, _RYL, x1=30, x2=310)
        s += _rcs([(6.3,7.8,6.1,7.55),(6.7,7.8,6.5,7.55),(4.2,4.4,2.6,2.85),(5.0,5.2,2.6,2.85)], x0=66, step=58, w=20)
        s += _rt(170, _ry(8.65), "SL  SL  " + L("စုနေတဲ့နေရာ", "stop-losses pile up"), _RYL, 11)
        s += _rt(170, _ry(1.55), "SL  SL", _RYL, 11)
        s += _rt(170, _ry(5.15), L("Swing / Equal High-Low / Round Number", "swing - equal highs/lows - round numbers"), _RFG, 10)
        return _rsvg("Liquidity", s)
    if key == "l_sweep": return _sc_sweep(mm)
    if key == "l_inducement":
        pts = [(28,3.2),(76,5.6),(116,4.6),(164,7.0),(204,7.7),(244,5.4),(292,3.4)]
        s = _rline(pts) + _rdots(pts)
        s += _rt(204, _ry(8.6), L("အတုအယောင် အတက်", "fake continuation"), _RYL, 10.5)
        s += _rarrow(238, 6.4, 286, 3.9, _RRD)
        s += _rt(210, _ry(2.1), L("ဆွဲဆောင်ပြီး ပြန်လှည့် (Liquidity ယူ)", "lure in, then reverse to take liquidity"), _RRD, 10)
        s += _rx(204, 6.55)
        return _rsvg("Inducement", s)
    if key == "l_no_sweep":
        s = _rhline(7.4, _RYL, x1=24, x2=150)
        s += _rcs([(5.2,6.9,5.0,6.65),(6.65,6.85,5.4,5.6)], x0=58, step=46, w=20)
        s += _rx(140, 8.55); s += _rt(78, _ry(8.55), L("Sweep မရှိ = မယူ", "no sweep = no reversal"), _RRD, 9.5)
        s += f'<line x1="182" y1="34" x2="182" y2="172" stroke="{_RGY}" stroke-opacity="0.5" stroke-dasharray="4 4"/>'
        s += _rhline(7.4, _RYL, x1=196, x2=326)
        s += _rcs([(5.4,8.15,5.25,6.1),(6.1,6.3,4.8,5.0)], x0=232, step=46, w=20)
        s += _rcheck(300, 8.9)
        s += _rt(262, _ry(3.5), L("Sweep ရှိမှ စဉ်းစား", "sweep first"), _RGR, 10.5)
        return _rsvg(L("Sweep မရှိဘဲ Reversal မယူပါနဲ့", "No Sweep, No Reversal"), s)
    if key == "l_equal":
        s = _rhline(7.6, _RYL, x1=30, x2=310)
        s += _rcs([(4.8,7.6,4.6,7.35),(5.6,7.6,5.4,7.35),(6.2,7.6,6.0,7.35)], x0=66, step=58, w=20)
        s += _rt(170, _ry(8.55), "Equal Highs — SL SL SL", _RYL, 11.5)
        s += _rarrow(262, 4.2, 262, 7.25, _RYL)
        s += _rt(262, _ry(3.35), L("ဈေး လာယူတတ်", "price comes for them"), _RYL, 10.5)
        s += _rt(120, _ry(2.2), L("Equal Lows လည်း အလားတူ (အောက်မှာ)", "equal lows mirror below"), _RGY, 10)
        return _rsvg("Equal Highs / Lows", s)
    if key == "o_bullish": return _sc_ob(mm, True)
    if key == "o_bearish": return _sc_ob(mm, False)
    if key == "o_confirm":
        s = _rzone(2.4, 3.6, _RBL, "OB", lx=66)
        s += _rhline(6.9, _RYL, x1=40, x2=170)
        s += _rcs([(4.2,4.35,2.6,2.85),(2.85,5.6,2.75,5.4),(5.4,7.6,5.3,7.4)], x0=58, step=44)
        s += _rcheck(150, 8.7); s += _rt(104, _ry(9.3), L("BOS = OB အတည်ပြု", "BOS = OB confirmed"), _RGR, 10)
        s += f'<line x1="196" y1="34" x2="196" y2="172" stroke="{_RGY}" stroke-opacity="0.5" stroke-dasharray="4 4"/>'
        s += _rzone(2.4, 3.6, _RBL, "OB", lx=238, x1=210, x2=326, opacity=0.12)
        s += _rcs([(4.0,4.15,2.6,2.85),(2.85,4.6,2.75,4.4),(4.4,4.6,3.7,3.9)], x0=232, step=40)
        s += _rx(300, 7.6); s += _rt(268, _ry(8.6), L("BOS မဖြစ် = အားနည်း", "no BOS = weak"), _RRD, 10.5)
        return _rsvg(L("OB အတည်ပြုချက်", "Confirm the OB"), s)
    if key == "o_mitigation":
        s = _rzone(2.4, 3.6, _RBL, "OB", lx=70)
        s += _rcs([(4.2,4.35,2.6,2.85),(2.85,6.2,2.75,6.0),(6.0,6.2,3.35,3.65),(3.65,5.6,3.55,5.4),
                   (5.4,5.6,3.5,3.8),(3.8,4.9,3.7,4.7)], x0=48, step=42)
        s += _rt(140, _ry(8.2), L("၁ ကြိမ် ပြန်ထိ (Mitigation)", "first return (mitigation)"), _RGR, 10.5)
        s += _rarrow(176, 7.7, 176, 4.1, _RGR)
        s += _rt(272, _ry(7.2), L("၂ ကြိမ်မြောက်", "second return"), _RGY, 10.5)
        s += _rt(272, _ry(6.45), L("= အားနည်း", "= weaker"), _RRD, 11)
        s += _rt(170, _ry(1.45), L("Fresh OB အကောင်းဆုံး", "a fresh OB is best"), _RYL, 10.5)
        return _rsvg("Mitigation", s)
    if key == "o_ob_fvg": return _sc_ob_fvg(mm)
    if key == "o_rectangle":
        s = _rzone(3.4, 6.1, _RBL, "", x1=96, x2=150, opacity=0.25)
        s += _rc(123, 5.7, 6.1, 3.4, 3.9, w=24)
        s += _rt(123, _ry(7.1), L("Body + မြီး အပြည့်", "full body + wick"), _RBL, 11)
        s += _rt(123, _ry(2.35), "Rectangle", _RBL, 11)
        s += _rt(252, _ry(8.3), "H4 / D1 OB", _RGR, 12)
        s += _rt(252, _ry(7.45), ">", _RFG, 14)
        s += _rt(252, _ry(6.5), "H1 OB", _RGY, 12)
        s += _rt(252, _ry(4.9), L("Timeframe ကြီးလေ အားကောင်း", "bigger timeframe = stronger"), _RGY, 10)
        return _rsvg(L("OB ကို Rectangle ဆွဲပါ", "Draw OBs as Rectangles"), s)
    if key == "f_definition":
        s = _rzone(5.3, 6.1, _RYL, "FVG", lx=92, x1=30, x2=160, opacity=0.32)
        s += _rcs([(3.6,5.3,3.4,5.1),(5.1,7.4,5.0,7.2),(6.1,8.2,6.1,8.0)], x0=56, step=44, w=20)
        s += _rt(92, _ry(9.3), "Bullish FVG", _RGR, 11)
        s += _rt(92, _ry(2.2), "C1 High < C3 Low", _RYL, 10.5)
        s += f'<line x1="182" y1="34" x2="182" y2="172" stroke="{_RGY}" stroke-opacity="0.5" stroke-dasharray="4 4"/>'
        s += _rzone(3.9, 4.7, _RYL, "FVG", lx=258, x1=196, x2=326, opacity=0.32)
        s += _rcs([(6.4,6.6,4.7,4.9),(4.9,5.0,2.6,2.8),(3.9,3.9,1.8,2.0)], x0=224, step=44, w=20)
        s += _rt(258, _ry(9.3), "Bearish FVG", _RRD, 11)
        s += _rt(258, _ry(0.95), "C1 Low > C3 High", _RYL, 10.5)
        return _rsvg("FVG — Fair Value Gap", s)
    if key == "f_fill":
        s = _rzone(4.6, 5.8, _RYL, "FVG", lx=70, opacity=0.3)
        s += _rhline(5.2, _RBL, dash="", x1=30, x2=310, width=2.4)
        s += _rt(282, _ry(5.65), "50% CE", _RBL, 11.5)
        s += _rcs([(3.4,4.6,3.2,4.4),(4.4,6.6,4.3,6.4),(5.8,7.8,5.8,7.6),
                   (7.6,7.8,5.15,5.4),(5.4,6.8,5.3,6.6)], x0=58, step=46, w=20)
        s += _rarrow(226, 8.7, 210, 5.5, _RYL)
        s += _rt(186, _ry(9.45), L("ဈေး FVG ကို ပြန်လာဖြည့်", "price returns to fill the FVG"), _RYL, 10)
        s += _rt(170, _ry(1.8), L("CE (50%) မှာ Entry ရှာပါ", "look for entries at the CE (50%)"), _RBL, 10.5)
        return _rsvg(L("FVG ပြန်ဖြည့်ခြင်း", "FVG Fill / CE"), s)
    if key == "f_ifvg":
        s = _rzone(5.2, 6.2, _RYL, "Bullish FVG", lx=64, x1=24, x2=190, opacity=0.3)
        s += _rcs([(3.8,5.2,3.6,5.0),(5.0,7.2,4.9,7.0),(6.2,8.2,6.2,8.0),
                   (8.0,8.2,4.4,4.65),(4.65,4.85,3.4,3.6)], x0=52, step=42, w=20)
        s += _rarrow(252, 8.6, 238, 6.6, _RRD)
        s += _rzone(5.2, 6.2, _RRD, "Bearish IFVG", lx=290, x1=196, x2=326, opacity=0.25)
        s += _rt(170, _ry(1.9), L("ဖောက်ပိတ်ရင် ဆန့်ကျင်ဘက် ဖြစ်သွား", "closed through = flips to the opposite side"), _RRD, 10.5)
        return _rsvg("IFVG — Inversion FVG", s)
    if key == "f_ob": return _sc_ob_fvg(mm)
    if key == "f_alone":
        s = _rzone(4.8, 5.9, _RYL, "FVG", lx=86, x1=24, x2=158, opacity=0.3)
        s += _rx(86, 7.8); s += _rt(86, _ry(3.7), L("FVG တစ်ခုတည်း မဝင်ပါနဲ့", "never on FVG alone"), _RRD, 10)
        s += _rt(170, _ry(5.35), "+", _RFG, 20)
        s += _rbox(196, 42, 126, 36, "Sweep", _RBL, 12)
        s += _rbox(196, 86, 126, 36, "CHOCH", _RGR, 12)
        s += _rcheck(259, 2.9)
        s += _rt(259, _ry(1.6), L("ပေါင်းအတည်ပြု", "confirm together"), _RGR, 10.5)
        return _rsvg(L("FVG အတည်ပြုချက်", "Confirm the FVG"), s)
    if key == "p_map": return _sc_premium(mm, "map")
    if key == "p_rule": return _sc_premium(mm, "rule")
    if key == "p_ote":
        s = _rzone(5.0, 9.3, _RRD, "Premium", lx=286, opacity=0.13)
        s += _rzone(0.9, 5.0, _RGR, "Discount", lx=286, opacity=0.13)
        s += _rhline(5.0, _RYL, dash="", width=2.2)
        s += _rzone(1.9, 3.3, _RYL, "OTE 62–79%", lx=120, x1=24, x2=216, opacity=0.35)
        pts = [(36,1.6),(96,9.0),(150,2.6),(216,8.2)]
        s += _rline(pts) + _rdots(pts)
        s += _rt(120, _ry(0.95), L("Discount ထဲက OTE = Entry အကောင်းဆုံး", "OTE in discount = best entry"), _RYL, 10)
        return _rsvg("OTE — Optimal Trade Entry", s)
    if key == "p_fib":
        pts = [(36,1.8),(92,8.8),(140,3.2)]
        s = _rline(pts, _RGR) + _rdots(pts, _RGR)
        s += _rarrow(44, 2.6, 84, 8.0, _RGR)
        s += _rt(92, _ry(9.7), L("Uptrend: Low -> High", "uptrend: low -> high"), _RGR, 10.5)
        s += _rzone(2.7, 4.0, _RYL, "62–79%", lx=92, x1=24, x2=160, opacity=0.3)
        s += f'<line x1="182" y1="34" x2="182" y2="172" stroke="{_RGY}" stroke-opacity="0.5" stroke-dasharray="4 4"/>'
        pts2 = [(204,8.8),(260,1.8),(308,7.4)]
        s += _rline(pts2, _RRD) + _rdots(pts2, _RRD)
        s += _rarrow(212, 8.0, 252, 2.6, _RRD)
        s += _rt(262, _ry(9.7), L("Downtrend: High -> Low", "downtrend: high -> low"), _RRD, 10.5)
        s += _rzone(6.6, 7.9, _RYL, "62–79%", lx=262, x1=196, x2=326, opacity=0.3)
        return _rsvg(L("Fibonacci ဆွဲနည်း", "How to Draw the Fib"), s)
    if key == "k_killzone": return _sc_timeline(mm, "killzone")
    if key == "k_asia":
        s = _rzone(4.2, 6.4, _RGY, "Asia Range", lx=60, x1=24, x2=160, opacity=0.18)
        s += _rcs([(5.0,6.4,4.8,6.15),(5.6,6.4,5.4,6.15),(5.0,5.2,4.2,4.45),(5.6,5.8,4.2,4.45)], x0=52, step=34)
        s += _rt(92, _ry(2.9), "Asia High / Low = Liquidity", _RYL, 10)
        s += _rcs([(5.8,7.9,5.65,6.15),(6.15,6.35,4.7,4.9),(4.9,5.1,3.6,3.8)], x0=206, step=42, w=20)
        s += _rhline(6.4, _RYL, x1=170, x2=326)
        s += _rt(256, _ry(8.7), L("London Open မှာ Sweep", "swept at London open"), _RYL, 10.5)
        s += _rarrow(292, 8.15, 262, 7.6)
        return _rsvg("Asia Session", s)
    if key == "k_entries": return _sc_timeline(mm, "entries")
    if key == "k_news": return _sc_timeline(mm, "news")
    if key == "e_step1":
        pts = [(36,2.4),(88,5.8),(128,4.2),(176,7.4),(216,5.8),(272,9.0)]
        s = _rline(pts) + _rdots(pts)
        for lab, x, p in [("HH",88,6.35),("HL",128,3.55),("HH",176,7.95),("HL",216,5.15)]:
            s += _rt(x, _ry(p), lab, _RGR, 10.5)
        s += _rt(170, _ry(1.35), L("D1/H4 Trend + Structure အရင်သိပါ", "know D1/H4 trend + structure first"), _RYL, 10.5)
        return _rsvg(L("အဆင့် ၁ — Structure", "Step 1 — Structure"), s)
    if key == "e_step2": return _sc_sweep(mm)
    if key == "e_step3": return _sc_choch(mm)
    if key == "e_step4": return _sc_ob_fvg(mm)
    if key == "e_step5":
        s = _rzone(2.2, 3.4, _RBL, "OB", lx=78)
        s += _rhline(8.6, _RGR, x1=170, x2=322); s += _rt(292, _ry(9.1), "TP", _RGR, 12)
        s += _rt(216, _ry(7.85), L("ဆန့်ကျင်ဘက် Liquidity", "opposing liquidity"), _RGR, 10)
        s += _rhline(4.3, _RYL, x1=120, x2=322); s += _rt(292, _ry(4.8), "Entry", _RYL, 11)
        s += _rhline(1.8, _RRD, x1=60, x2=322); s += _rt(292, _ry(2.05), "SL", _RRD, 12)
        s += _rcs([(5.6,5.8,4.6,4.85),(4.85,5.0,2.55,4.3),(4.3,6.4,4.2,6.2),(6.2,8.4,6.1,8.2)], x0=66, step=46)
        s += _rt(150, _ry(0.7), L("SL = Sweep/OB အပြင်", "SL beyond sweep / OB"), _RRD, 10.5)
        return _rsvg(L("အဆင့် ၅ — SL / TP", "Step 5 — SL / TP"), s)
    if key == "e_step6":
        s = f'<rect x="60" y="{_ry(5.2)}" width="70" height="{_ry(3.2)-_ry(5.2)}" fill="{_RRD}" fill-opacity="0.8"/>'
        s += f'<rect x="190" y="{_ry(9.2)}" width="70" height="{_ry(5.2)-_ry(9.2)}" fill="{_RGR}" fill-opacity="0.8"/>'
        s += _rt(95, _ry(6.0), "Risk 1R", _RRD, 12)
        s += _rt(225, _ry(9.75), "Reward 2R+", _RGR, 12)
        s += _rt(170, _ry(2.2), "R:R >= 1:2 - Risk 1–2%", _RYL, 13)
        s += _rt(170, _ry(1.2), L("Lot Size Calculator နဲ့ တွက်ပါ", "calculate with a lot size calculator"), _RGY, 10.5)
        return _rsvg(L("အဆင့် ၆ — R:R စစ်ပါ", "Step 6 — Check R:R"), s)
    if key == "e_invalidation":
        s = _rzone(3.6, 4.8, _RBL, "OB / FVG", lx=48)
        s += _rcs([(6.8,7.0,5.9,6.1),(6.1,6.3,4.35,4.6),(4.6,4.8,3.0,3.25),(3.25,3.45,2.2,2.4)], x0=66, step=46, w=20)
        s += _rx(230, 6.6)
        s += _rt(238, _ry(7.85), L("ဖောက်ပိတ်ရင် Idea မှား — ထွက်ပါ", "close through = idea wrong, exit"), _RRD, 10.5)
        s += _rhline(2.0, _RRD, x1=180, x2=322)
        s += _rt(252, _ry(2.75), L("SL ရွှေ့မပစ်ပါနဲ့", "never move the SL away"), _RRD, 10.5)
        s += _rx(196, 2.75, s=8)
        return _rsvg("Invalidation", s)

    if key.startswith("crt_"):
        # CRT sample scenes: range 3..7, mid 5
        def base():
            x=_rzone(3.0,7.0,_RBL,"",opacity=0.14)
            x+=_rhline(7.0,_RRD,x1=24,x2=326); x+=_rhline(3.0,_RGR,x1=24,x2=326)
            x+=_rhline(5.0,_RYL,x1=24,x2=326,dash="6 4")
            x+=_rt(300,_ry(7.35),"CRH",_RRD,11); x+=_rt(300,_ry(2.55),"CRL",_RGR,11)
            x+=_rt(300,_ry(5.35),"50%",_RYL,11)
            return x
        if key=="crt_range":
            x=base(); x+=_rcs([(4.0,7.0,3.0,6.2)],x0=90,step=50,w=34)
            x+=_rt(107,_ry(8.3),L("Candle 1 = Range","Candle 1 = range"),_RBL,12)
            x+=_rt(230,_ry(8.3),L("High-Low အပြည့်","full high to low"),_RFG,11)
            return _rsvg("CRT Range Candle",x)
        if key=="crt_sweep_long":
            x=base(); x+=_rcs([(4.0,7.0,3.0,6.2),(5.8,6.4,2.2,4.6)],x0=70,step=70,w=30)
            x+=_rarrow(210,3.4,260,6.6,_RGR); x+=_rt(235,_ry(8.3),L("Low sweep → Long bias","low swept -> long bias"),_RGR,11)
            x+=_rt(140,_ry(1.4),L("Range ထဲ ပြန်ပိတ်ရမယ်","must close back inside"),_RYL,11)
            return _rsvg("CRT Sweep Low",x)
        if key=="crt_sweep_short":
            x=base(); x+=_rcs([(6.0,7.0,3.0,3.8),(4.2,7.8,3.6,5.4)],x0=70,step=70,w=30)
            x+=_rarrow(210,6.6,260,3.4,_RRD); x+=_rt(235,_ry(8.6),L("High sweep → Short bias","high swept -> short bias"),_RRD,11)
            x+=_rt(140,_ry(1.4),L("Range ထဲ ပြန်ပိတ်ရမယ်","must close back inside"),_RYL,11)
            return _rsvg("CRT Sweep High",x)
        if key=="crt_target":
            x=base(); x+=_rcs([(4.0,7.0,3.0,6.2),(5.8,6.4,2.2,4.6),(4.6,5.6,4.4,5.4),(5.4,7.0,5.2,6.8)],x0=50,step=62,w=26)
            x+=_rcheck(285,7.0); x+=_rt(170,_ry(8.6),L("TP1 50% → TP2 တစ်ဖက်","TP1 50% -> TP2 opposite side"),_RGR,11)
            return _rsvg("CRT Target",x)
        if key=="crt_mss":
            x=base(); x+=_rcs([(4.0,7.0,3.0,6.2),(5.8,6.4,2.2,4.6)],x0=50,step=62,w=26)
            x+=_rline([(190,4.2),(225,5.2),(255,4.7),(300,6.3)],_RGR,3)
            x+=_rhline(5.2,_RYL,x1=190,x2=326,dash="5 4")
            x+=_rt(255,_ry(8.4),"15m MSS",_RGR,12)
            x+=_rt(255,_ry(1.5),L("Swing ဖောက်ပိတ်မှ confirm","close through swing = confirm"),_RYL,10)
            return _rsvg("CRT 15m MSS Confirmation",x)
        if key=="crt_invalid":
            x=base(); x+=_rcs([(4.0,7.0,3.0,6.2),(5.8,6.2,2.4,2.7)],x0=70,step=70,w=30)
            x+=_rx(240,5.0); x+=_rt(240,_ry(8.4),L("Range အပြင် ပိတ် = ပျက်","close outside = invalid"),_RRD,11)
            x+=_rt(170,_ry(1.4),L("နှစ်ဖက်လုံး sweep = မယူပါနဲ့","both sides swept = skip"),_RYL,11)
            return _rsvg("CRT Invalidation",x)
        if key=="crt_backtest":
            x=_rbox(24,54,88,50,"H1/H4",_RRD,15)+_rbox(126,54,88,50,"D1",_RYL,15)+_rbox(234,54,88,50,"Paper",_RGR,14)
            x+=_rt(68,132,L("fee ပြီး အရှုံး","lost after fees"),_RRD,10)
            x+=_rt(170,132,L("sample သေး","small sample"),_RYL,10)
            x+=_rt(278,132,L("အရင် စမ်းကြည့်","test first"),_RGR,10)
            x+=_rt(170,166,L("Entry အကြံပေးခြင်း မဟုတ်","not entry advice"),_RFG,11)
            return _rsvg("CRT Backtest Note",x)
    raise KeyError(key)

_RULE_DIAGRAM_KEYS = {
    "pa": ["pa_trend","pa_tf","pa_sr_entry","pa_close","pa_confluence","pa_sl","pa_sr_ahead","pa_bias",
           "sr_what","sr_zone","sr_touches","sr_tf","sr_role","sr_break","sr_fresh","sr_ahead",
           "ma_bias","ma_order","ma_slope","ma_dynamic","ma_cross","ma_stretched","ma_sr",
           "c_hammer","c_shooting","c_bull_engulf","c_bear_engulf","c_doji","c_location","c_confirm","c_wick","c_tf"],
    "smc": ["s_structure","s_bos","s_choch","s_choch_alone","s_structure_tf","s_bos_close",
            "l_where","l_sweep","l_inducement","l_no_sweep","l_equal",
            "o_bullish","o_bearish","o_confirm","o_mitigation","o_ob_fvg","o_rectangle",
            "f_definition","f_fill","f_ifvg","f_ob","f_alone",
            "p_map","p_rule","p_ote","p_fib",
            "k_killzone","k_asia","k_entries","k_news",
            "e_step1","e_step2","e_step3","e_step4","e_step5","e_step6","e_invalidation"],
}

def _rule_diagram_svg(key):
    return _d(language == "Myanmar (မြန်မာ)", key)

def _show_rule_rows(mm_text, en_text, keys):
    """Render each rule bullet with its own diagram beside it
    (below it on narrow screens — Streamlit columns stack)."""
    mm_lines = [ln.strip() for ln in mm_text.strip().splitlines() if ln.strip()]
    en_lines = [ln.strip() for ln in en_text.strip().splitlines() if ln.strip()]
    lines = mm_lines if language == "Myanmar (မြန်မာ)" else en_lines
    for i, line in enumerate(lines):
        text_col, pic_col = st.columns([3, 2])
        with text_col:
            st.markdown(line)
        with pic_col:
            if i < len(keys):
                st.image("data:image/svg+xml;utf8," + quote(_rule_diagram_svg(keys[i])),
                         use_container_width=True)
        st.markdown(
            "<div style='border-bottom:1px solid rgba(128,128,128,0.18);"
            "margin:2px 0 10px 0'></div>", unsafe_allow_html=True)

def _rule_diagram_caption():
    st.caption(t("ပုံတွေက သရုပ်ဖော်ပုံ (sample) တွေပဲ ဖြစ်ပြီး live price မဟုတ်ပါ၊ entry အကြံပေးခြင်းလည်း မဟုတ်ပါ။",
                 "Diagrams are sample illustrations only — not live prices and not entry advice."))

def show_pa_rules():
    _rule_diagram_caption()
    st.subheader(t("📏 Price Action Rules", "📏 Price Action Rules"))
    _show_rule_rows("""
- **Trend နဲ့အတူ Trade လုပ်ပါ** — ဈေးက MA200 (D1+H4) အပေါ်မှာဆို Long Bias ပဲ၊ အောက်မှာဆို Short Bias ပဲ။
- **D1 → H4 → H1** — D1 က Direction၊ H4 က Setup၊ H1 က Entry Timing။
- **S/R နားမှာပဲ ဝင်ပါ** — Support နားမှာ Long၊ Resistance နားမှာ Short။ Range အလယ်မှာ မဝင်ပါနဲ့။
- **Candle ပိတ်ပြီးမှ ဝင်ပါ** — ပုံစံပေါ်နေတုန်း (မပိတ်သေးတဲ့ Candle) မှာ မဝင်ပါနဲ့။
- **Pattern + S/R ပေါင်းမှ အားကောင်းတယ်** — Pattern တစ်ခုတည်းက အားနည်းတယ်။
- **SL က Pattern Candle ရဲ့ Low/High အောက်/အပေါ်မှာ ထားပါ**၊ Risk 1–2% ပဲ ယူပါ (Lot Size Calculator နဲ့ တွက်ပါ)။
- **ရှေ့မှာ S/R ကြီး ပိတ်နေရင် မဝင်ပါနဲ့** — Target မရောက်ခင် Resistance/Support နဲ့ တိုးနိုင်တယ်။
- **H4 နဲ့ D1 Bias ကွဲနေရင် စောင့်ပါ** — နှစ်ခုလုံး တူတဲ့ ဘက်မှ ဝင်ပါ။
""", """
- **Trade with the trend** — price above MA200 (D1+H4) means long bias only; below means short bias only.
- **D1 → H4 → H1** — D1 sets direction, H4 sets the setup, H1 times the entry.
- **Enter only near S/R** — longs near support, shorts near resistance; never mid-range.
- **Wait for the candle to CLOSE** — never enter on a forming pattern.
- **Pattern + S/R confluence is strong** — a pattern alone is weak.
- **Place SL below/above the pattern candle's low/high**, risk only 1–2% per trade (use a lot size calculator).
- **Do not enter when a major S/R sits just ahead** — it can block the target.
- **If H4 and D1 bias disagree, wait** — enter only when both agree.
""", ['pa_trend', 'pa_tf', 'pa_sr_entry', 'pa_close', 'pa_confluence', 'pa_sl', 'pa_sr_ahead', 'pa_bias'])

    st.subheader(t("🧱 Support & Resistance — စည်းမျဉ်းအပြည့်အစုံ", "🧱 Support & Resistance — Full Rules"))
    _show_rule_rows("""
- **S/R ဆိုတာ ဘာလဲ** — ဈေးရပ်တန့်ခဲ့တဲ့ နေရာ: Swing High/Low (Pivot), အကြိမ်များများ ထိခဲ့တဲ့ ဈေး, Round Number (ဥပမာ BTC $60,000), မနေ့က/အပတ်က High/Low။
- **Zone နဲ့ ဆွဲပါ** — S/R က တိကျတဲ့ မျဉ်းမဟုတ်, ဈေးတန်း (Zone) ပါ။ Zone အကျယ် ≈ ဈေးရဲ့ 0.5–1% (သို့ ATR ရဲ့ 10–25%)။
- **ထိလေ အားကောင်းလေ** — 2 ကြိမ်ထိတာ အတည်ပြုတယ်, 3+ ကြိမ်က အားကောင်းတယ်။ ဒါပေမဲ့ ထိများလေ ဖောက်ထွက်နိုင်ခြေ များလေ (Order တွေ ကုန်သွားလို့)။
- **Timeframe ကြီးလေ အားကောင်းလေ** — D1 S/R > H4 S/R > H1 S/R။
- **Role Reversal** — Resistance ဖောက်ထွက်ပြီးရင် Support ဖြစ်သွားတယ်, Support ဖောက်ကျပြီးရင် Resistance ဖြစ်သွားတယ်။ ဖောက်ပြီး ပြန်လာထိတဲ့ Retest က အတည်ပြုချက်ပဲ။
- **Break အတည်ပြုချက်** — Candle ပိတ်ပြီးမှ ဖောက်တယ်လို့ ယူပါ။ Wick ပဲ ဖောက်ပြီး ပြန်ဝင်လာရင် Fakeout ပါ။
- **Fresh Zone က အကောင်းဆုံး** — တစ်ခါမှ မထိရသေးတဲ့ Zone မှာ Order တွေ ကျန်သေးတယ်။ ထိပြီးသား Zone က အားနည်းလာတယ်။
- **ရှေ့မှာ S/R ရှိနေရင် မဝင်ပါနဲ့** — Target လမ်းမှာ Resistance/Support ပိတ်နေရင် အမြတ် မရောက်နိုင်ဘူး။
""", """
- **What S/R is** — where price stopped before: swing highs/lows (pivots), prices touched many times, round numbers (e.g. BTC $60,000), yesterday's / last week's high/low.
- **Draw zones, not lines** — S/R is a price zone, not an exact line. Zone width ≈ 0.5–1% of price (or 10–25% of ATR).
- **More touches = stronger** — 2 touches confirm it, 3+ is strong. But the more it is touched, the more likely it breaks (orders get used up).
- **Bigger timeframe = stronger** — D1 S/R > H4 S/R > H1 S/R.
- **Role reversal** — a broken resistance becomes support; a broken support becomes resistance. A retest after the break is the confirmation.
- **Confirm the break** — only count a break after the candle CLOSES beyond the level. A wick poking through and coming back is a fakeout.
- **Fresh zones are best** — an untested zone still has orders left. A much-tested zone gets weaker.
- **Do not enter when S/R sits ahead** — if resistance/support blocks the path to your target, the profit cannot be reached.
""", ['sr_what', 'sr_zone', 'sr_touches', 'sr_tf', 'sr_role', 'sr_break', 'sr_fresh', 'sr_ahead'])

    st.subheader(t("📉 Moving Average (MA) — စည်းမျဉ်း", "📉 Moving Average (MA) — Rules"))
    _show_rule_rows("""
- **MA200 = Trend Bias** — ဈေး MA200 အပေါ်မှာ = Long Bias ပဲ, အောက်မှာ = Short Bias ပဲ။ D1 MA200 က အရေးအကြီးဆုံးပါ။
- **MA အစီအစဉ်** — MA20 > MA50 > MA200 = Uptrend အားကောင်း။ ပြောင်းပြန်ဆို Downtrend အားကောင်း။ MA တွေ ရောထွေးနေရင် Range ပါ။
- **MA Slope** — MA တက်နေရင် Uptrend, ကျဆင်းနေရင် Downtrend, ပြားနေရင် Range။ Slope ပြားနေချိန် MA Signal ကို မယုံပါနဲ့။
- **MA = Dynamic S/R** — Uptrend မှာ ဈေးကျလာပြီး MA20/MA50 မှာ ရပ်ပြီး ပြန်တက်တာ ဝယ်ဖို့ အခွင့်အရေး။ MA အောက် ပိတ်ကျသွားရင် Trend အားနည်းပြီ။
- **Golden / Death Cross** — MA50 က MA200 ကို အပေါ်/အောက် ဖောက်တာ။ နောက်ကျတဲ့ Signal မို့ အတည်ပြုချက်အဖြစ်ပဲ သုံးပါ, Entry Signal အဖြစ် မသုံးပါနဲ့။
- **ဈေးနဲ့ MA ဝေးနေရင် သတိထား** — ဈေး MA200 နဲ့ အရမ်းဝေးနေရင် ပျမ်းမျှဈေးဆီ ပြန်ရောက်ခြင်း (Mean Reversion) ဖြစ်နိုင်တယ်။ လိုက်မဝင်ပါနဲ့, Pullback စောင့်ပါ။
- **MA + S/R ပေါင်းသုံးပါ** — MA200 နဲ့ S/R Zone တိုက်ဆိုင်တဲ့နေရာက Confluence အကောင်းဆုံးပါ။
""", """
- **MA200 = trend bias** — price above MA200 = long bias only; below = short bias only. D1 MA200 matters most.
- **MA order** — MA20 > MA50 > MA200 = strong uptrend; reversed = strong downtrend; tangled MAs = ranging market.
- **MA slope** — rising MA = uptrend, falling = downtrend, flat = range. Do not trust MA signals when the slope is flat.
- **MA = dynamic S/R** — in an uptrend, price dipping to MA20/MA50 and bouncing is a buying opportunity. A close below the MA weakens the trend.
- **Golden / Death Cross** — MA50 crossing above/below MA200. It lags, so use it only as confirmation, never as an entry signal.
- **Too far from the MA is dangerous** — price stretched far from MA200 can snap back (mean reversion). Do not chase; wait for a pullback.
- **Combine MA with S/R** — where MA200 meets an S/R zone is the best confluence.
""", ['ma_bias', 'ma_order', 'ma_slope', 'ma_dynamic', 'ma_cross', 'ma_stretched', 'ma_sr'])

    st.subheader(t("🕯️ Candle Pattern — စည်းမျဉ်း", "🕯️ Candle Pattern — Rules"))
    _show_rule_rows("""
- **Hammer** — Lower Wick ≥ Body 2 ဆ, Upper Wick ≤ Body။ Downtrend / Support နားမှာ ပေါ်မှ အားကောင်းတယ်။ SL = Candle Low အောက်။
- **Shooting Star** — Upper Wick ≥ Body 2 ဆ, Lower Wick ≤ Body။ Uptrend / Resistance နားမှာ ပေါ်မှ အားကောင်းတယ်။ SL = Candle High အပေါ်။
- **Bullish Engulfing** — အနီဖယောင်းတိုင်ရဲ့ Body ကို အစိမ်းဖယောင်းတိုင်က အပြည့်ငုံထားတာ (Open ≤ အရင် Close, Close ≥ အရင် Open)။ SL = Engulfing Candle Low အောက်။
- **Bearish Engulfing** — အစိမ်းဖယောင်းတိုင်ရဲ့ Body ကို အနီဖယောင်းတိုင်က အပြည့်ငုံထားတာ။ SL = Engulfing Candle High အပေါ်။
- **Doji** — Body သေးသေး, Wick နှစ်ဖက်ရှည် = ဆုံးဖြတ်ချက် မပြတ်သေးဘူး။ Doji တစ်ခုတည်းနဲ့ မဝင်ပါနဲ့, နောက် Candle အတည်ပြုမှ ယူပါ။
- **နေရာက အရေးအကြီးဆုံးပါ** — Pattern က S/R Zone, MA, Round Number နားမှာ ပေါ်မှ အားကောင်းတယ်။ Range အလယ်မှာ ပေါ်တဲ့ Pattern ကို လျစ်လျူရှုပါ။
- **အတည်ပြုချက် လိုတယ်** — Pattern Candle ပိတ်ပြီးမှ ယူပါ။ နောက် Candle က Pattern ဘက်ကို ဆက်သွားမှ အတည်ပြုတယ်။ Volume များရင် ပိုအားကောင်းတယ်။
- **Wick အချိုး စစ်ပါ** — Wick က Body ရဲ့ 2 ဆထက် နည်းရင် Pattern အားနည်းတယ်။ Body ကြီးပြီး Wick သေးတဲ့ Candle က Pattern မဟုတ်ဘူး။
- **Timeframe ကြီးလေ အားကောင်းလေ** — D1 Pattern > H4 Pattern > H1 Pattern။
""", """
- **Hammer** — lower wick ≥ 2× body, upper wick ≤ body. Strong only after a downtrend / near support. SL below the candle low.
- **Shooting Star** — upper wick ≥ 2× body, lower wick ≤ body. Strong only after an uptrend / near resistance. SL above the candle high.
- **Bullish Engulfing** — a green candle fully engulfs the previous red body (open ≤ prior close, close ≥ prior open). SL below the engulfing candle's low.
- **Bearish Engulfing** — a red candle fully engulfs the previous green body. SL above the engulfing candle's high.
- **Doji** — tiny body, long wicks both sides = indecision. Never enter on a doji alone; wait for the next candle to confirm.
- **Location matters most** — a pattern is strong only near an S/R zone, an MA or a round number. Ignore patterns in the middle of a range.
- **Wait for confirmation** — take the pattern only after its candle closes. The next candle continuing in the pattern's direction confirms it; higher volume makes it stronger.
- **Check the wick ratio** — a wick shorter than 2× the body makes a weak pattern. A big body with a small wick is not a pattern.
- **Bigger timeframe = stronger pattern** — D1 pattern > H4 pattern > H1 pattern.
""", ['c_hammer', 'c_shooting', 'c_bull_engulf', 'c_bear_engulf', 'c_doji', 'c_location', 'c_confirm', 'c_wick', 'c_tf'])

    st.subheader(t("✅ Analysis လုပ်တဲ့အခါ စဉ်းစားရမယ့် Checklist", "✅ Analysis Checklist — Everything to Consider"))
    st.markdown(t("""
- ☐ **D1 Trend သိပြီလား?** (MA200 အပေါ်/အောက်, HH/HL သို့မဟုတ် LH/LL)
- ☐ **H4 Structure သိပြီလား?** (Trend လား, Range လား, BOS ရှိလား)
- ☐ **ဈေးက ဘယ် S/R Zone နားမှာလဲ?** (Support / Resistance / အလယ်)
- ☐ **H4 နဲ့ D1 Bias တူလား?** (ကွဲနေရင် စောင့်ပါ)
- ☐ **Candle Pattern ရှိလား?** (ဘယ် Pattern, ဘယ် Timeframe, နေရာမှန်လား)
- ☐ **Confluence ဘယ်နှစ်ခု ရှိလဲ?** (အနည်းဆုံး 2–3 ခု — S/R + Pattern, MA + S/R, Pattern + MA…)
- ☐ **R:R အနည်းဆုံး 1:2 ရှိလား?** (SL/TP တွက်ပြီးပြီလား — Lot Size Calculator)
- ☐ **ရှေ့မှာ S/R ပိတ်နေလား?** (Target လမ်းမှာ Resistance/Support ရှိလား)
- ☐ **သတင်းကြီး ရှိလား?** (CPI, FOMC, NFP — သတင်းမတိုင်ခင် မဝင်ပါနဲ့)
- ☐ **Session ဘယ်အချိန်လဲ?** (London/NY Open = Volatility များ, Asia = တိတ်ဆိတ်တယ်)
- ☐ **Risk 1–2% ပဲလား?** (Lot တွက်ပြီးပြီလား — Lot Size Calculator)
- ☐ **Invalidation သိလား?** (ဘယ်ဈေးရောက်ရင် ဒီ Idea မှားပြီလဲ)
- ☐ **စိတ်အေးနေလား?** (FOMO / Revenge မဟုတ်လား — Tab 4 Checklist)
""",
"""
- ☐ **Do you know the D1 trend?** (Above/below MA200, HH/HL or LH/LL)
- ☐ **Do you know the H4 structure?** (Trending, ranging, or a BOS?)
- ☐ **Where is price vs S/R?** (Near support / resistance / mid-range)
- ☐ **Do H4 and D1 bias agree?** (If not, wait)
- ☐ **Is there a candle pattern?** (Which pattern, which timeframe, right location?)
- ☐ **How many confluences?** (At least 2–3 — S/R + pattern, MA + S/R, pattern + MA…)
- ☐ **Is R:R at least 1:2?** (SL/TP calculated — Lot Size Calculator)
- ☐ **Is S/R blocking the path?** (Resistance/support between entry and target?)
- ☐ **Is big news coming?** (CPI, FOMC, NFP — do not enter before news)
- ☐ **Which session is it?** (London/NY open = volatile, Asia = quiet)
- ☐ **Is risk only 1–2%?** (Lot size calculated — Lot Size Calculator)
- ☐ **Do you know the invalidation?** (At what price is this idea wrong?)
- ☐ **Are you calm?** (Not FOMO / revenge — Tab 4 checklist)
"""))

def show_smc_rules():
    _rule_diagram_caption()
    st.subheader(t("🏗️ 1. Market Structure — BOS / CHOCH", "🏗️ 1. Market Structure — BOS / CHOCH"))
    _show_rule_rows("""
- **HH / HL = Uptrend** — High ပိုမြင့်, Low ပိုမြင့် ဆက်တိုက်ဖြစ်နေတာ။ **LH / LL = Downtrend** — High ပိုနိမ့်, Low ပိုနိမ့် ဆက်တိုက်ဖြစ်နေတာ။
- **BOS (Break of Structure)** — Trend ဆက်သွားတဲ့ အတည်ပြုချက်။ Uptrend မှာ HH အသစ် ဖောက်တာ, Downtrend မှာ LL အသစ် ဖောက်တာ။
- **CHOCH (Change of Character)** — Trend ပြောင်းနိုင်တဲ့ ပထမလက္ခဏာ။ Uptrend မှာ HL ဖောက်ကျတာ, Downtrend မှာ LH ဖောက်တက်တာ။
- **CHOCH တစ်ခုတည်းနဲ့ Reversal မယူပါနဲ့** — Liquidity Sweep + OB/FVG နဲ့ ပေါင်းအတည်ပြုမှ ယူပါ။
- **Structure ကို D1/H4 မှာ ဆွဲပါ, H1 မှာ အတည်ပြုပါ။** D1 Swing > H4 Swing — Timeframe ကြီးတဲ့ Swing က ပိုအရေးကြီးတယ်။
- **BOS/CHOCH အတည်ပြုချက်** — Candle ပိတ်ပြီးမှ ယူပါ။ Wick ပဲ ဖောက်ပြီး ပြန်ဝင်လာတာ အတည်မယူပါနဲ့။
""", """
- **HH / HL = uptrend** — higher highs and higher lows in a row. **LH / LL = downtrend** — lower highs and lower lows in a row.
- **BOS (Break of Structure)** — confirmation the trend continues. A new HH in an uptrend, a new LL in a downtrend.
- **CHOCH (Change of Character)** — the first sign the trend may change. A HL broken down in an uptrend, a LH broken up in a downtrend.
- **Never take a reversal on CHOCH alone** — confirm it with a liquidity sweep + OB/FVG.
- **Draw structure on D1/H4, confirm on H1.** D1 swings matter more than H4 swings.
- **Confirm BOS/CHOCH** — only after the candle CLOSES beyond the level. A wick poking through and coming back does not count.
""", ['s_structure', 's_bos', 's_choch', 's_choch_alone', 's_structure_tf', 's_bos_close'])

    st.subheader(t("💧 2. Liquidity — Sweep / Stop Hunt", "💧 2. Liquidity — Sweep / Stop Hunt"))
    _show_rule_rows("""
- **Liquidity ဆိုတာ** — လူတွေ SL ထားတဲ့ နေရာ။ Swing High/Low အပေါ်/အောက်, Equal High/Low (ဈေးနှုန်းတူ ၂ ခုနှင့်အထက်), Round Number, မနေ့က High/Low, Asia Range High/Low။
- **Sweep / Stop Hunt** — ဈေးက Liquidity ကို Wick နဲ့ ဖောက်ယူပြီး Body ပြန်ဝင်လာတာ။ Sweep ပြီးရင် ပြောင်းပြန်ဘက် ရွေ့ဖို့ အလားအလာများတယ်။
- **Inducement** — Liquidity ယူဖို့ ဆွဲဆောင်တဲ့ အတုအယောင် ရွေ့လျားမှု။ Trend ဆက်မယ်လို့ ထင်အောင် လုပ်ပြီး ပြန်လှည့်တာ။
- **Sweep မရှိဘဲ Reversal မယူပါနဲ့** — Sweep က Smart Money ဝင်တဲ့ လက္ခဏာ။
- **Equal High/Low ကို ရှာပါ** — အဲဒီနေရာမှာ SL တွေ စုနေလို့ ဈေး လာယူတတ်တယ်။
""", """
- **Liquidity is where people put their stop-losses** — above/below swing highs/lows, equal highs/lows (2+ at the same price), round numbers, yesterday's high/low, Asia range high/low.
- **Sweep / stop hunt** — price grabs liquidity with a wick, then the body comes back inside. After a sweep, a move in the opposite direction is likely.
- **Inducement** — a fake move that lures traders in so liquidity can be taken (looks like the trend continues, then it reverses).
- **No reversal without a sweep** — the sweep is the sign smart money has entered.
- **Look for equal highs/lows** — stop-losses pile up there, so price often comes to take them.
""", ['l_where', 'l_sweep', 'l_inducement', 'l_no_sweep', 'l_equal'])

    st.subheader(t("🧱 3. Order Block (OB)", "🧱 3. Order Block (OB)"))
    _show_rule_rows("""
- **Bullish OB** — အားကောင်းတဲ့ အတက် မစခင် နောက်ဆုံး Down Candle ရဲ့ Range။ ဈေး အဲဒီကို ပြန်လာရင် ဝယ်ဖို့ Zone။
- **Bearish OB** — အားကောင်းတဲ့ အကျ မစခင် နောက်ဆုံး Up Candle ရဲ့ Range။ ဈေး အဲဒီကို ပြန်လာရင် ရောင်းဖို့ Zone။
- **OB အတည်ပြုချက်** — OB ကနေ ထွက်သွားတဲ့ ရွေ့လျားမှုက BOS ဖြစ်ရမယ်။ BOS မဖြစ်တဲ့ OB က အားနည်းတယ်။
- **Mitigation** — ဈေး OB ကို ပြန်လာထိပြီး ပြန်ထွက်သွားတာ။ OB ကို တစ်ခါ Mitigate ပြီးရင် ဒုတိယအကြိမ် အားနည်းသွားတယ် — Fresh OB က အကောင်းဆုံး။
- **OB + FVG ပေါင်းတဲ့နေရာ = Entry Zone အကောင်းဆုံး။** OB တစ်ခုတည်းနဲ့ မဝင်ပါနဲ့။
- **OB ကို Rectangle နဲ့ ဆွဲပါ** — Body + Wick အပြည့် ပါဝင်အောင်။ H4/D1 OB က H1 OB ထက် အားကောင်းတယ်။
""", """
- **Bullish OB** — the range of the last down candle before the move up. When price comes back there, it is a buying zone.
- **Bearish OB** — the range of the last up candle before the move down. When price comes back there, it is a selling zone.
- **Confirm the OB** — the move away from the OB must be a BOS. An OB without a BOS is weak.
- **Mitigation** — price comes back to the OB and leaves again. After one mitigation the OB is weaker the second time — a fresh OB is best.
- **OB + FVG together = the best entry zone.** Never enter on an OB alone.
- **Draw OBs as rectangles** — include the full body + wick. H4/D1 OBs are stronger than H1 OBs.
""", ['o_bullish', 'o_bearish', 'o_confirm', 'o_mitigation', 'o_ob_fvg', 'o_rectangle'])

    st.subheader(t("🕳️ 4. FVG (Fair Value Gap)", "🕳️ 4. FVG (Fair Value Gap)"))
    _show_rule_rows("""
- **FVG ဆိုတာ** — ၃ ဖယောင်းတိုင် ဆက်တိုက်မှာ အလယ်ဖယောင်းတိုင်ရဲ့ Wick တွေကြား ကွက်လပ်။ Candle 1 High < Candle 3 Low = Bullish FVG။ Candle 1 Low > Candle 3 High = Bearish FVG။
- **ဈေးက FVG ကို ပြန်လာဖြည့်တတ်တယ်** — အထူးသဖြင့် 50% (CE — Consequent Encroachment)။ CE မှာ Entry ရှာပါ။
- **IFVG (Inversion FVG)** — FVG ကို ဖောက်ပိတ်သွားရင် ဆန့်ကျင်ဘက် FVG ဖြစ်သွားတယ် (Bullish FVG ဖောက်ကျရင် Bearish IFVG)။
- **FVG + OB ပေါင်းတဲ့နေရာ = High Probability Entry။**
- **FVG တစ်ခုတည်းနဲ့ မဝင်ပါနဲ့** — Liquidity Sweep / CHOCH နဲ့ ပေါင်းအတည်ပြုပါ။
""", """
- **FVG (Fair Value Gap)** — a gap between the wicks of the middle candle in 3 candles in a row. Candle 1 high < candle 3 low = bullish FVG. Candle 1 low > candle 3 high = bearish FVG.
- **Price often comes back to fill the FVG** — especially the 50% level (CE — Consequent Encroachment). Look for entries at the CE.
- **IFVG (Inversion FVG)** — when an FVG is closed through, it flips to the opposite side (a bullish FVG broken down becomes a bearish IFVG).
- **FVG + OB together = high-probability entry.**
- **Never enter on an FVG alone** — confirm with a liquidity sweep / CHOCH.
""", ['f_definition', 'f_fill', 'f_ifvg', 'f_ob', 'f_alone'])

    st.subheader(t("⚖️ 5. Premium / Discount + OTE", "⚖️ 5. Premium / Discount + OTE"))
    _show_rule_rows("""
- **Equilibrium (50%)** — Dealing Range ရဲ့ အလယ်။ အပေါ်ပိုင်း = Premium (ဈေးကြီးတဲ့ Zone — ရောင်းဖို့), အောက်ပိုင်း = Discount (ဈေးပေါတဲ့ Zone — ဝယ်ဖို့)။
- **Premium မှာ မဝယ်ပါနဲ့, Discount မှာ မရောင်းပါနဲ့** — SMC ရဲ့ အခြေခံစည်းမျဉ်းပါ။
- **OTE (Optimal Trade Entry)** — Fibonacci 62%–79% Retracement Zone။ Discount/Premium ထဲက OTE မှာ Entry အကောင်းဆုံး။
- **Fib ဆွဲနည်း** — Uptrend Pullback အတွက် Swing Low ကနေ Swing High အထိ, Downtrend Pullback အတွက် Swing High ကနေ Swing Low အထိ ဆွဲပါ (62–79% Zone က Pullback ဘက်မှာ ကျရမယ်)။
""", """
- **Equilibrium (50%)** — the middle of the dealing range. Above it = premium (expensive zone — sell there), below it = discount (cheap zone — buy there).
- **Never buy in premium, never sell in discount** — the basic rule of SMC.
- **OTE (Optimal Trade Entry)** — the Fibonacci 62%–79% retracement zone. The best entries are at an OTE inside discount/premium.
- **How to draw the Fib** — from swing low to swing high for an uptrend pullback; from swing high to swing low for a downtrend pullback (the 62–79% zone must sit on the pullback side).
""", ['p_map', 'p_rule', 'p_ote', 'p_fib'])

    st.subheader(t("🕐 6. Session / Killzone", "🕐 6. Session / Killzone"))
    _show_rule_rows("""
- **London Killzone (Yangon ~13:30–16:30 ဆောင်းရာသီ / ~12:30–15:30 နွေရာသီ), New York Killzone (~18:30–21:30 ဆောင်း / ~17:30–20:30 နွေ) — အချိန်က Daylight Saving ကြောင့် ရာသီအလိုက် ၁ နာရီ ရွေ့ပါတယ်** — Volatility အများဆုံး, SMC Setup အများဆုံး ပေါ်တတ်တယ်။
- **Asia Session (ခန့်မှန်း 05:30–13:30 Yangon)** — Range ဖြစ်တတ်တယ်။ Asia High/Low က Liquidity ဖြစ်ပြီး London Open မှာ Sweep လုပ်တတ်တယ်။
- **Killzone မှာ Entry ရှာပါ** — Asia Session အလယ်မှာ Entry မရှာပါနဲ့။
- **သတင်းကြီး (CPI/FOMC/NFP) အချိန်မှာ Killzone လည်း မဝင်ပါနဲ့။**
""", """
- **London killzone (Yangon ~13:30–16:30 winter / ~12:30–15:30 summer), New York killzone (~18:30–21:30 winter / ~17:30–20:30 summer) — times shift by 1 hour with daylight saving** — the most volatile times, when most SMC setups appear.
- **Asia session (roughly 05:30–13:30 Yangon)** — usually ranging. Asia high/low is liquidity that often gets swept at the London open.
- **Look for entries in killzones** — do not hunt entries in the middle of the Asia session.
- **Do not enter even in a killzone around big news (CPI / FOMC / NFP).**
""", ['k_killzone', 'k_asia', 'k_entries', 'k_news'])

    st.subheader(t("🎯 7. SMC Entry Model — အဆင့်ဆင့်", "🎯 7. SMC Entry Model — Step by Step"))
    _show_rule_rows("""
- **အဆင့် 1** — D1/H4 Trend နဲ့ Structure သိပါ (HH/HL သို့မဟုတ် LH/LL)။
- **အဆင့် 2** — Liquidity Sweep စောင့်ပါ (Swing High/Low, Equal High/Low ကို ဖောက်ယူပြီး ပြန်ဝင်လာတာ)။
- **အဆင့် 3** — CHOCH အတည်ပြုပါ (Candle ပိတ်ပြီးမှ)။
- **အဆင့် 4** — OB + FVG ပေါင်းတဲ့ Zone မှာ Entry ရှာပါ (Discount မှာ Long, Premium မှာ Short)။
- **အဆင့် 5** — SL = Sweep Low/High အပြင် (OB အောက်/အပေါ် အနည်းငယ်), TP = ဆန့်ကျင်ဘက် Liquidity (နောက် Swing High/Low)။
- **အဆင့် 6** — R:R အနည်းဆုံး 1:2 စစ်ပါ, Risk 1–2% ပဲ (Lot Size Calculator)။
- **Invalidation** — ဈေး OB/FVG ကို ဖောက်ပိတ်သွားရင် Idea မှားပြီ, ထွက်ပါ။ SL ကို ရွှေ့မပစ်ပါနဲ့။
""", """
- **Step 1** — Know the D1/H4 trend and structure (HH/HL or LH/LL).
- **Step 2** — Wait for a liquidity sweep (a swing high/low or equal high/low taken out, then price coming back inside).
- **Step 3** — Confirm the CHOCH (after the candle closes).
- **Step 4** — Look for an entry where OB + FVG overlap (long in discount, short in premium).
- **Step 5** — SL beyond the sweep low/high (just past the OB), TP at the opposing liquidity (the next swing high/low).
- **Step 6** — Check R:R is at least 1:2, risk only 1–2% (Lot Size Calculator).
- **Invalidation** — if price closes through the OB/FVG, the idea is wrong: exit. Never move the SL away.
""", ['e_step1', 'e_step2', 'e_step3', 'e_step4', 'e_step5', 'e_step6', 'e_invalidation'])

    st.subheader(t("✅ SMC Checklist", "✅ SMC Checklist"))
    st.markdown(t("""
- ☐ **D1/H4 Structure သိပြီလား?** (BOS/CHOCH ဘယ်မှာလဲ)
- ☐ **Liquidity Sweep ဖြစ်ပြီလား?** (ဘယ် Swing ကို ယူသွားလဲ)
- ☐ **OB + FVG ပေါင်းတဲ့ Zone ရှိလား?**
- ☐ **Premium/Discount မှန်လား?** (Discount = Long, Premium = Short)
- ☐ **OTE (62–79%) ထဲမှာ ရှိလား?**
- ☐ **Killzone အချိန်လား?** (London / NY Open)
- ☐ **R:R 1:2+ ရှိလား?** (SL = Sweep အပြင်, TP = ဆန့်ကျင်ဘက် Liquidity)
- ☐ **သတင်းကြီး မရှိဘူးလား?** (CPI / FOMC / NFP)
- ☐ **Invalidation သိလား?** (ဘယ်ဈေးရောက်ရင် Idea မှားပြီလဲ)
""",
"""
- ☐ **Do you know the D1/H4 structure?** (Where is the BOS/CHOCH?)
- ☐ **Has liquidity been swept?** (Which swing was taken?)
- ☐ **Is there an OB + FVG overlap zone?**
- ☐ **Is it the right premium/discount side?** (Discount = long, premium = short)
- ☐ **Is it inside the OTE (62–79%)?**
- ☐ **Is it killzone time?** (London / NY open)
- ☐ **Is R:R 1:2 or better?** (SL beyond the sweep, TP at opposing liquidity)
- ☐ **Is there no big news?** (CPI / FOMC / NFP)
- ☐ **Do you know the invalidation?** (At what price is this idea wrong?)
"""))


def show_crt_rules():
    _rule_diagram_caption()
    st.subheader(t("🕯️ CRT (Candle Range Theory) — အခြေခံ", "🕯️ CRT (Candle Range Theory) — Basics"))
    st.write(t("CRT ဆိုတာ Candle တစ်လုံးရဲ့ High–Low Range ကို ကြည့်ပြီး နောက် Candle က တစ်ဖက်ကို Sweep လုပ်ကာ Range ထဲ ပြန်ပိတ်ရင် ဆန့်ကျင်ဘက် Target ကို မျှော်တဲ့ နည်းပါ။ ဒီ App မှာ H1 Range + 15m MSS Confirmation ပုံစံကို သုံးထားပါတယ်။",
               "CRT reads one candle's high-low range: if the next candle sweeps one side and closes back inside, the opposite side becomes the target. This app uses an H1 range with 15m MSS confirmation."))
    _show_rule_rows("""
- **Range Candle (Candle 1)** — ပိတ်ပြီးသား H1 Candle ရဲ့ High (CRH) နဲ့ Low (CRL) အပြည့်က Range ပါ။ အလယ် 50% က Equilibrium ပါ။
- **Sweep Low → Long Bias** — နောက် H1 Candle က CRL အောက် ဖောက်ပြီး Range ထဲ ပြန်ပိတ်ရင် Long ဘက် စဉ်းစားတဲ့ Setup ပါ။
- **Sweep High → Short Bias** — နောက် H1 Candle က CRH အပေါ် ဖောက်ပြီး Range ထဲ ပြန်ပိတ်ရင် Short ဘက် စဉ်းစားတဲ့ Setup ပါ။
- **Target** — TP1 က Range 50%, TP2 က Range ရဲ့ ဆန့်ကျင်ဘက် အစွန်းပါ။ SL က Sweep Extreme အပြင်ဘက်မှာ ထားတဲ့ အယူအဆပါ။
- **15m MSS Confirmation** — H1 Sweep ပိတ်ပြီးမှ 15m မှာ အနီးဆုံး Swing ကို Trade Direction အတိုင်း Close နဲ့ ဖောက်ရင် Confirmation ရပါတယ်။ MSS မရသေးရင် Setup မပြည့်သေးပါ။
- **Invalidation** — Sweep Candle က Range အပြင်မှာ ပိတ်ရင်၊ နှစ်ဖက်လုံး Sweep လုပ်ရင်၊ ဒါမှမဟုတ် Sweep Extreme ကို ပြန်ဖောက်ပိတ်ရင် Setup ပျက်ပါတယ်။
- **Backtest သတိပေးချက်** — Mechanical H1/H4 CRT က Fee ထည့်ရင် အရှုံးထွက်ခဲ့ပြီး D1 Filtered က Sample အရမ်းသေးပါတယ်။ ဒါကြောင့် Paper-observe အရင် လုပ်ပါ၊ Entry အကြံပေးခြင်း မဟုတ်ပါ။
""", """
- **Range candle (Candle 1)** — the full high (CRH) to low (CRL) of a closed H1 candle is the range. The 50% middle is equilibrium.
- **Sweep low -> long bias** — if the next H1 candle trades below CRL and closes back inside the range, it is a long-side setup idea.
- **Sweep high -> short bias** — if the next H1 candle trades above CRH and closes back inside the range, it is a short-side setup idea.
- **Target** — TP1 is the range 50%, TP2 is the opposite extreme of the range. The stop-loss concept sits beyond the sweep extreme.
- **15m MSS confirmation** — after the H1 sweep closes inside, a 15m close through the nearest swing in the trade direction confirms it. Without MSS the setup is not complete.
- **Invalidation** — if the sweep candle closes outside the range, sweeps both sides, or price closes back through the sweep extreme, the setup is invalid.
- **Backtest warning** — mechanical H1/H4 CRT lost after fees in testing, and the filtered D1 sample was very small. Paper-observe first; this is not entry advice.
""", ['crt_range','crt_sweep_long','crt_sweep_short','crt_target','crt_mss','crt_invalid','crt_backtest'])
    st.warning(t("⚠️ CRT ကို ကိုယ်တိုင် Paper မှာ အရင် စမ်းကြည့်ပါ။ Tab 3 CRT Section က အခြေအနေကို စာနဲ့ပဲ ပြတာပါ — ဝင်ဖို့ အကြံပေးတာ မဟုတ်ပါ။",
                 "⚠️ Paper-test CRT yourself first. The Tab 3 CRT section only shows status in words — it is not entry advice."))

with tabs[0]:
    st.header(t("📊 Technical Analysis", "📊 Technical Analysis"))
    STOCK_PAIRS = ["SNDKUSDT", "SPCXUSDT", "NVDAUSDT", "TSLAUSDT", "AAPLUSDT", "MSFTUSDT", "AMZNUSDT", "METAUSDT", "GOOGLUSDT", "AMDUSDT", "AVGOUSDT", "PLTRUSDT", "NFLXUSDT", "MUUSDT", "COINUSDT", "MSTRUSDT", "HOODUSDT", "CRCLUSDT", "INTCUSDT"]
    PAIR_CATEGORIES = {
        "All": ALL_PAIRS + FX_PAIRS,
        "Stock": STOCK_PAIRS,
        "Forex": FX_PAIRS,
        "Crypto": [p for p in ALL_PAIRS if p not in STOCK_PAIRS],
    }
    pa_category = st.radio(t("အမျိုးအစား", "Category"), list(PAIR_CATEGORIES), horizontal=True, key="pa_category")
    _pair_col, _wl_col = st.columns(2, vertical_alignment="top")  # Pair + Whitelist: same top alignment/height
    def _sync_pair_from_whitelist(_clicked=None):
        _prev_wl = st.session_state.get("_whitelist_prev", [])
        _cur_wl = st.session_state.get("whitelist", [])
        _added = [_clicked] if _clicked else [p for p in _cur_wl if p not in _prev_wl]
        st.session_state["_whitelist_prev"] = list(_cur_wl)
        save_whitelist(list(_cur_wl), False)
        if _added:
            _pair = _added[-1]
            if _pair not in PAIR_CATEGORIES.get(st.session_state.get("pa_category"), []):
                for _cat, _pairs in PAIR_CATEGORIES.items():
                    if _cat != "All" and _pair in _pairs:
                        st.session_state["pa_category"] = _cat
                        break
                else:
                    st.session_state["pa_category"] = "All"
            st.session_state["pa_pair"] = _pair
    def _toggle_whitelist_pair():
        _pair = st.session_state.get("pa_pair")
        if not _pair:
            return
        _cur_wl = list(st.session_state.get("whitelist", []))
        if _pair in _cur_wl:
            _cur_wl.remove(_pair)
        else:
            _cur_wl.append(_pair)
        st.session_state["whitelist"] = _cur_wl
        st.session_state["_whitelist_prev"] = list(_cur_wl)
        save_whitelist(list(_cur_wl), False)
    if "_whitelist_prev" not in st.session_state:
        st.session_state["_whitelist_prev"] = list(st.session_state.get("whitelist", []))
    def _pick_whitelist_pair():
        _pair = st.session_state.get("wl_pick")
        if _pair:
            _sync_pair_from_whitelist(_pair)
    with _wl_col:
        # Searchable whitelist dropdown (like the Pair selector); picking sets the main Pair.
        wl = list(st.session_state.get("whitelist", []))
        only_wl = False
        if not wl:
            st.selectbox(t("⭐ Select Pair from Whitelist", "⭐ Select Pair from Whitelist"), [], disabled=True, placeholder=t("Whitelist ထဲမှာ Pair မရှိသေးပါ", "No pairs in the whitelist yet"))  # same height as Pair selector when empty
        else:
            if st.session_state.get("pa_pair") in wl:
                st.session_state["wl_pick"] = st.session_state["pa_pair"]
            elif st.session_state.get("wl_pick") not in wl:
                st.session_state["wl_pick"] = wl[0]
            st.selectbox(
            t("⭐ Whitelist မှ Pair ရွေးပါ", "⭐ Select Pair from Whitelist"), wl, key="wl_pick",
                  placeholder=t("Whitelist ရှာရန်…", "Search whitelist…"), on_change=_pick_whitelist_pair)
    _category_pairs = PAIR_CATEGORIES[pa_category]
    _pa_options = [p for p in _category_pairs if p in wl] if only_wl else _category_pairs
    if not _pa_options:
        _pa_options = _category_pairs
    PA_PAIRS = wl if only_wl and wl else ALL_PAIRS + FX_PAIRS
    if st.session_state.get("pa_pair") not in _pa_options:
        st.session_state["pa_pair"] = _pa_options[0]
    with _pair_col:
        _sel_col, _star_col = st.columns([6, 1], vertical_alignment="bottom"); pa_pair = _sel_col.selectbox(t("Pair ရွေးပါ", "Select Pair"), _pa_options, key="pa_pair"); _in_wl = pa_pair in wl; _star_col.button("⭐" if _in_wl else "☆", key="wl_star_toggle", on_click=_toggle_whitelist_pair, type="primary" if _in_wl else "secondary", help=t("Whitelist မှ ဖယ်ရန်" if _in_wl else "Whitelist ထဲ ထည့်ရန်", "Remove from whitelist" if _in_wl else "Add to whitelist"))
        _in_wl = pa_pair in wl
        chart_link_buttons(pa_pair)

    k1d = get_pair_klines(pa_pair, "1d", 250)
    k4h = get_pair_klines(pa_pair, "4h", 250)
    if not k1d or not k4h:
        st.warning(t("Data ဆွဲမရပါ — အင်တာနက် စစ်ပြီး Refresh လုပ်ပါ။",
                     "Could not fetch data — check your connection and refresh."))
    else:
        c1d, c4h = closed_candles(k1d), closed_candles(k4h)
        price = c1d[-1][3]
        ma200_d1 = sma([k[3] for k in c1d], 200)
        ma200_h4 = sma([k[3] for k in c4h], 200)
        votes = []
        if ma200_d1 is not None:
            votes.append(1 if price > ma200_d1 else -1)
        if ma200_h4 is not None:
            votes.append(1 if price > ma200_h4 else -1)
        pat4h = detect_patterns(c4h)
        pat1d = detect_patterns(c1d)
        for p in pat4h + pat1d:
            votes.append(1 if p in ("Hammer", "Bullish Engulfing") else -1)
        s = sum(votes)
        bias = t("📈 Bullish", "📈 Bullish") if s > 0 else (t("📉 Bearish", "📉 Bearish") if s < 0 else t("➖ Neutral / Mixed", "➖ Neutral / Mixed"))
        k1h = get_pair_klines(pa_pair, "1h", 250); c1h = closed_candles(k1h) if k1h else []; ma200_h1 = sma([k[3] for k in c1h], 200); _tf = lambda _ma: ("📈 Bullish", "#16a34a") if _ma is not None and price > _ma else (("📉 Bearish", "#dc2626") if _ma is not None else ("➖ Neutral", "#6b7280")); (_d1, _d1c), (_h4, _h4c), (_h1, _h1c) = _tf(ma200_d1), _tf(ma200_h4), _tf(ma200_h1); _bc = "#16a34a" if s > 0 else ("#dc2626" if s < 0 else "#6b7280"); _res = min([k[1] for k in c4h[-100:] if k[1] > price], default=max(k[1] for k in c4h[-100:])); _sup = max([k[2] for k in c4h[-100:] if k[2] < price], default=min(k[2] for k in c4h[-100:])); st.markdown(f"<div style='border:1px solid rgba(128,128,128,.35);border-radius:16px;padding:16px 18px;margin:8px 0'><div style='display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px'><div><div style='opacity:.7;font-size:.85rem'>{pa_pair} — {t('လက်ရှိအခြေအနေ', 'Current Picture')}</div><div style='font-size:2.4rem;font-weight:800;line-height:1.1'>{fmt_p(price)}</div></div><span style='background:{_bc};color:#fff;padding:6px 14px;border-radius:999px;font-weight:700'>{bias}</span></div><div style='display:flex;gap:8px;flex-wrap:wrap;margin-top:12px'><span style='flex:1;min-width:100px;border:1px solid rgba(128,128,128,.3);border-radius:12px;padding:8px 10px'><b>D1</b> <span style='color:{_d1c};font-weight:700'>{_d1}</span><br><small style='opacity:.7'>MA200 {fmt_p(ma200_d1) if ma200_d1 is not None else '—'}</small></span><span style='flex:1;min-width:100px;border:1px solid rgba(128,128,128,.3);border-radius:12px;padding:8px 10px'><b>H4</b> <span style='color:{_h4c};font-weight:700'>{_h4}</span><br><small style='opacity:.7'>MA200 {fmt_p(ma200_h4) if ma200_h4 is not None else '—'}</small></span><span style='flex:1;min-width:100px;border:1px solid rgba(128,128,128,.3);border-radius:12px;padding:8px 10px'><b>H1</b> <span style='color:{_h1c};font-weight:700'>{_h1}</span><br><small style='opacity:.7'>MA200 {fmt_p(ma200_h1) if ma200_h1 is not None else '—'}</small></span></div><div style='margin-top:12px;opacity:.7;font-size:.85rem'>{t('အဓိကအဆင့်များ', 'Key Levels')} (H4)</div><div style='display:flex;gap:8px;flex-wrap:wrap;margin-top:4px'><span style='flex:1;min-width:140px;border-radius:12px;padding:8px 10px;background:rgba(220,38,38,.12)'><small>🔴 {t('Resistance', 'Key Resistance')}</small><br><b style='font-size:1.15rem'>{fmt_p(_res)}</b> <small>({(_res / price - 1) * 100:+.2f}%)</small></span><span style='flex:1;min-width:140px;border-radius:12px;padding:8px 10px;background:rgba(22,163,74,.12)'><small>🟢 {t('Support', 'Key Support')}</small><br><b style='font-size:1.15rem'>{fmt_p(_sup)}</b> <small>({(_sup / price - 1) * 100:+.2f}%)</small></span></div></div>", unsafe_allow_html=True)
        st.caption(t("Bias က MA200 (D1+H4) အပေါ်/အောက် + H4/D1 Pattern တွေကို ပေါင်းပြီး တွက်ထားတာပါ — Trade ဝင်ဖို့ အမိန့်မဟုတ်ပါ၊ ကိုယ့် Analysis နဲ့ အတည်ပြုပါ။",
                     "Bias combines price vs MA200 (D1+H4) and H4/D1 patterns — it is not a trade call; confirm with your own analysis."))
    ta_mode = st.radio(t("Analysis Mode ရွေးပါ", "Choose Analysis Mode"),
                       ["Price Action", "SMC (Smart Money)", "CRT (Candle Range)"], horizontal=True, key="ta_mode")
    if ta_mode == "Price Action":
        show_pa_rules()
    elif ta_mode == "CRT (Candle Range)":
        show_crt_rules()
    else:
        show_smc_rules()

# ==========================================
# TAB 2: Fundamental Analysis (live data)
# ==========================================
with tabs[1]:
    st.header(t("🌍 Fundamental Analysis", "🌍 Fundamental Analysis"))
    st.write(t("Trade မလုပ်ခင် ဒီ Dashboard ကို တစ်ချက်ကြည့်ပါ — ဈေးကွက် အခြေအနေ တစ်ခုလုံး ခြုံငုံမိသွားမယ်။",
               "Check this dashboard before trading — it shows the whole market picture at a glance."))

    dxy_price, dxy_chg = fetch_yahoo("DX-Y.NYB")
    y10_price, y10_chg = fetch_yahoo("^TNX")
    btc_price, btc_chg = fetch_binance_ticker("BTCUSDT")
    eth_price, eth_chg = fetch_binance_ticker("ETHUSDT")
    spx_price, spx_chg = fetch_yahoo("^GSPC")
    ndx_price, ndx_chg = fetch_yahoo("^IXIC")
    vix_price, vix_chg = fetch_yahoo("^VIX")
    fng_value, fng_class = fetch_fear_greed()

    def show_metric(col, label, price, chg, fmt="{:,.2f}", suffix=""):
        if price is not None:
            col.metric(label=label, value=fmt.format(price) + suffix,
                       delta=f"{chg:+.2f}%" if chg is not None else None)
        else:
            col.metric(label=label, value="—")

    st.subheader(t("💵 Dollar & Bonds", "💵 Dollar & Bonds"))
    r1c1, r1c2 = st.columns(2)
    show_metric(r1c1, "DXY (US Dollar Index)", dxy_price, dxy_chg)
    show_metric(r1c2, "US 10Y Yield", y10_price, y10_chg, suffix="%")
    st.caption(t("DXY တက်ရင် BTC/Gold ဖိအားများတယ်။ 10Y Yield တက်ရင် Dollar အားကောင်းပြီး Crypto အတွက် အနှုတ်လက္ခဏာ ဖြစ်တတ်တယ်။",
                 "A rising DXY pressures BTC/Gold. A rising 10Y Yield strengthens the dollar and usually weighs on crypto."))

    st.subheader(t("🪙 Crypto", "🪙 Crypto"))
    r2c1, r2c2, r2c3 = st.columns(3)
    show_metric(r2c1, "BTC/USDT (24h)", btc_price, btc_chg, fmt="${:,.0f}")
    show_metric(r2c2, "ETH/USDT (24h)", eth_price, eth_chg, fmt="${:,.2f}")
    if fng_value is not None:
        r2c3.metric(label=t("Fear & Greed Index", "Fear & Greed Index"),
                    value=f"{fng_value} — {fng_class}")
    else:
        r2c3.metric(label=t("Fear & Greed Index", "Fear & Greed Index"), value="—")
    st.caption(t("Fear & Greed: 0-25 Extreme Fear (လူတွေ ကြောက်ပြီး ရောင်းနေချိန် — သတိထားဝယ်ဖို့ အခွင့်အရေး ဖြစ်တတ်တယ်)၊ 75-100 Extreme Greed (လူတွေ အရမ်းပျော်နေချိန် — သတိထားရမယ့်အချိန်)။",
                 "Fear & Greed: 0-25 Extreme Fear (panic selling — often a careful buying opportunity), 75-100 Extreme Greed (euphoria — time to be careful)."))
    fund_crypto = st.selectbox(t("🔍 နောက် Crypto Pair ရွေးကြည့်ပါ", "🔍 Pick another crypto pair to check"),
                               ALL_PAIRS, index=ALL_PAIRS.index("SOLUSDT"), key="fund_crypto")
    fc_price, fc_chg = fetch_futures_ticker(fund_crypto)
    fc1, _, _ = st.columns(3)
    show_metric(fc1, f"{fund_crypto} (24h)", fc_price, fc_chg, fmt=price_fmt(fc_price))
    st.caption(t("Futures ဈေး — 24 နာရီ အပြောင်းအလဲ။",
                 "Futures price — 24h change."))
    st.write(t("₿ Crypto Market — Dominance & Funding", "₿ Crypto Market — Dominance & Funding"))
    btc_dom, eth_dom, total_mcap, mcap_chg = fetch_coingecko_global()
    d1, d2, d3 = st.columns(3)
    show_metric(d1, "BTC Dominance", btc_dom, None, fmt="{:.1f}%")
    show_metric(d2, "ETH Dominance", eth_dom, None, fmt="{:.1f}%")
    show_metric(d3, t("စုစုပေါင်း Market Cap", "Total Market Cap"),
                total_mcap / 1e12 if total_mcap else None, mcap_chg, fmt="${:,.2f}T")
    btc_fr, btc_oi = fetch_funding_oi("BTCUSDT")
    eth_fr, eth_oi = fetch_funding_oi("ETHUSDT")
    f1, f2, f3, f4 = st.columns(4)
    show_metric(f1, "BTC Funding (8h)", btc_fr * 100 if btc_fr is not None else None, None, fmt="{:+.4f}%")
    show_metric(f2, "BTC Open Interest", btc_oi / 1e9 if btc_oi else None, None, fmt="${:,.2f}B")
    show_metric(f3, "ETH Funding (8h)", eth_fr * 100 if eth_fr is not None else None, None, fmt="{:+.4f}%")
    show_metric(f4, "ETH Open Interest", eth_oi / 1e9 if eth_oi else None, None, fmt="${:,.2f}B")
    st.caption(t("BTC Dominance တက်နေရင် Altcoin တွေ အားနည်းနေတယ်၊ ကျနေရင် Altcoin တွေ အားကောင်းလာတယ်။ Funding + ဆိုရင် Long တွေ Short တွေကို ပေးနေရတယ် (Long စုနေတယ်) — +0.05% အထက်ဆို Long ဘက် တော်တော်ပူနေပြီ။",
                 "Rising BTC Dominance means alts are weak; falling dominance means alts are strengthening. Positive funding means longs pay shorts (crowded long) — above +0.05% per 8h is very hot."))

    st.subheader(t("📈 US Stocks", "📈 US Stocks"))
    r3c1, r3c2, r3c3 = st.columns(3)
    show_metric(r3c1, "S&P 500", spx_price, spx_chg)
    show_metric(r3c2, "Nasdaq", ndx_price, ndx_chg)
    show_metric(r3c3, "VIX (Fear Index)", vix_price, vix_chg)
    fund_stock = st.selectbox(t("🔍 US Stock ရွေးကြည့်ပါ", "🔍 Pick a US stock to check"),
                              list(US_STOCKS.keys()),
                              format_func=lambda s: f"{s} — {US_STOCKS[s]}",
                              key="fund_stock")
    fs_price, fs_chg = fetch_yahoo(fund_stock)
    fs1, _, _ = st.columns(3)
    show_metric(fs1, f"{fund_stock} — {US_STOCKS[fund_stock]}", fs_price, fs_chg,
                fmt=price_fmt(fs_price))
    # --- short complete analysis for the picked stock (Wai 2026-11-30) ---
    sa = fetch_stock_analysis(fund_stock)
    if sa:
        st.subheader(t(f"📋 {fund_stock} သုံးသပ်ချက် အကျဉ်း", f"📋 {fund_stock} — quick analysis"))
        sa1, sa2, sa3 = st.columns(3)
        show_metric(sa1, t("1 ပတ် အပြောင်းအလဲ", "1-week change"), sa["chg_1w"], None, fmt="{:+.2f}%")
        show_metric(sa2, t("1 လ အပြောင်းအလဲ", "1-month change"), sa["chg_1m"], None, fmt="{:+.2f}%")
        show_metric(sa3, "RSI (14)", sa["rsi"], None, fmt="{:.0f}")
        sb1, sb2, sb3 = st.columns(3)
        show_metric(sb1, "MA50", sa["ma50"], None, fmt=price_fmt(sa["ma50"]))
        show_metric(sb2, "MA200", sa["ma200"], None, fmt=price_fmt(sa["ma200"]))
        show_metric(sb3, "52W High", sa["hi52"], None, fmt=price_fmt(sa["hi52"]))
        st.write(stock_analysis_text(sa, fund_stock, US_STOCKS[fund_stock]))
        st.caption(t("ဒါက ဈေးကွက်အချက်အလက်အရ သုံးသပ်ချက်သာ — ဝယ်ဖို့ / ရောင်းဖို့ အကြံပေးခြင်းမဟုတ်ပါ။ Data: Yahoo Finance (1y daily)။",
                     "Market-data analysis only — NOT buy/sell advice. Data: Yahoo Finance (1y daily)."))
    else:
        st.caption(t("Stock သုံးသပ်ချက် data မရသေးပါ — ပြန်စစ်ပါ။",
                     "Stock analysis data unavailable — please retry."))
    # --- pre-buy fundamental checklist (Wai 2026-11-30: P/E စသည်) ---
    st.subheader(t(f"🛒 {fund_stock} ဝယ်ခင် စစ်ရမယ့် Checklist", f"🛒 {fund_stock} — check before buying"))
    fund = fetch_stock_fundamentals(fund_stock)
    if fund:
        fdf = fundamental_checklist_rows(fund)
        st.dataframe(fdf, hide_index=True, use_container_width=True)
        n_ok = int((fdf[t("အကဲဖြတ်", "Verdict")] == "✅").sum())
        n_warn = int((fdf[t("အကဲဖြတ်", "Verdict")] == "⚠️").sum())
        n_bad = int((fdf[t("အကဲဖြတ်", "Verdict")] == "❌").sum())
        st.write(t(f"အကဲဖြတ် ၈ ချက်မှာ ✅ {n_ok} ချက် ကောင်းတယ် · ⚠️ {n_warn} ချက် သတိထားရမယ် · ❌ {n_bad} ချက် အားနည်းတယ်။ (Dividend Yield က အချက်အလက်သက်သက်ပါ)",
                   f"Of 8 verdict checks: ✅ {n_ok} good · ⚠️ {n_warn} watch · ❌ {n_bad} weak. (Dividend yield is info only.)"))
        st.caption(t("P/E ဆိုတာ ဈေး ÷ တစ်ရှယ်ယာ အမြတ် — ဂဏန်း နည်းလေ စျေးသက်သာလေ။ Growth Stock (NVDA လို) တွေက P/E မြင့်တာ ပုံမှန်ပါ — P/E တစ်ခုတည်းနဲ့ မဆုံးဖြတ်ပါနဲ့၊ Technical (Tab 1) နဲ့ Trend (အပေါ် သုံးသပ်ချက်) နဲ့ပါ တွဲစစ်ပါ။ ဒါက စစ်ဆေးတဲ့ Checklist သက်သက် — ဝယ်ဖို့ အကြံပေးခြင်းမဟုတ်ပါ။",
                     "P/E is price ÷ earnings per share — lower means cheaper. Growth stocks (like NVDA) normally carry a high P/E, so never judge on P/E alone — combine it with the technicals (Tab 1) and the trend analysis above. This is a screening checklist only — NOT buy advice."))
    else:
        st.caption(t("Fundamental data (P/E စသည်) မရသေးပါ — Yahoo က ခဏတာ ငြင်းနေတယ်၊ နောက်မှ ပြန်စစ်ပါ။",
                     "Fundamental data (P/E etc.) unavailable — Yahoo refused for now, please retry later."))
    st.caption(t("S&P 500 / Nasdaq ကျရင် Crypto လည်း အတူလိုက်ကျတတ်တယ်။ VIX 20 အထက်ဆိုရင် ဈေးကွက် ကြောက်နေပြီလို့ ဆိုလိုတယ်။",
                 "When S&P 500 / Nasdaq fall, crypto often follows. VIX above 20 means the market is fearful."))

    st.subheader(t("🥇 ရွှေငွေ & 🛢️ ရေနံ", "🥇 Gold & Silver & 🛢️ Oil"))
    mcol, ocol = st.columns(2)
    with mcol:
        fund_metal = st.selectbox(t("ရွှေငွေ ရွေးပါ", "Pick a metal"),
                                  list(METALS.keys()),
                                  format_func=lambda s: METALS[s], key="fund_metal")
        fm_price, fm_chg = fetch_yahoo(fund_metal)
        show_metric(mcol, METALS[fund_metal], fm_price, fm_chg, fmt=price_fmt(fm_price))
    with ocol:
        fund_oil = st.selectbox(t("ရေနံ ရွေးပါ", "Pick an oil"),
                                list(OILS.keys()),
                                format_func=lambda s: OILS[s], key="fund_oil")
        fo_price, fo_chg = fetch_yahoo(fund_oil)
        show_metric(ocol, f"{OILS[fund_oil]} Oil", fo_price, fo_chg, fmt=price_fmt(fo_price))
    st.caption(t("ရွှေတက်နေရင် လူတွေ Safe Haven ရှာနေတယ်လို့ အဓိပ္ပာယ်ရတယ်။ ရေနံဈေးတက်ရင် Inflation စိုးရိမ်စိတ် တက်လာတတ်တယ်။",
                 "Rising gold means people are seeking a safe haven. Rising oil often lifts inflation worries."))

    st.subheader(t("💱 Forex", "💱 Forex"))
    fund_fx = st.selectbox(t("🔍 Forex Pair ရွေးကြည့်ပါ", "🔍 Pick a Forex pair to check"),
                           FX_PAIRS, key="fund_fx")
    fx_price, fx_chg = fetch_yahoo(FX_YAHOO[fund_fx])
    fx1, _, _ = st.columns(3)
    show_metric(fx1, fund_fx, fx_price, fx_chg, fmt=price_fmt(fx_price))
    st.caption(t("Forex ဈေးက Yahoo Finance ကပါ — DXY နဲ့ တွဲကြည့်ပါ။",
                 "Forex prices from Yahoo Finance — read them together with DXY."))

    st.subheader(t("🏦 ဗဟိုဘဏ် Meeting များ", "🏦 Central Bank Meetings"))
    now_ygn = datetime.now(YGN)
    ff_events = fetch_ff_calendar()
    rows = []
    for e in ff_events:
        title = e.get("title", "")
        if not any(k in title.lower() for k in CB_KEYWORDS):
            continue
        try:
            dt = datetime.fromisoformat(e["date"]).astimezone(YGN)
        except Exception:
            continue
        if dt < now_ygn:
            continue
        rows.append({
            t("နေ့ရက် · အချိန် (Yangon)", "Date · Time (Yangon)"): dt.strftime("%a %d %b, %H:%M"),
            t("နိုင်ငံ", "Country"): e.get("country", ""),
            "Event": title,
            t("အရေးကြီးမှု", "Impact"): impact_label(e.get("impact", "")),
        })
    if rows:
        st.write(t("📅 ဒီအပတ် ဗဟိုဘဏ် Event များ (Live)", "📅 This week's central bank events (live)"))
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    else:
        st.info(t("ဒီအပတ် ဗဟိုဘဏ် Event Calendar ဆွဲမရပါ — အောက်က လာမယ့် Rate Decision များကို ကြည့်ပါ။",
                  "Could not load this week's central bank calendar — see the upcoming rate decisions below."))
    hi_rows = []
    for e in ff_events:
        title = e.get("title", "")
        if e.get("impact") != "High":
            continue
        if any(k in title.lower() for k in CB_KEYWORDS):
            continue
        try:
            dt = datetime.fromisoformat(e["date"]).astimezone(YGN)
        except Exception:
            continue
        if dt < now_ygn:
            continue
        hi_rows.append({
            t("နေ့ရက် · အချိန် (Yangon)", "Date · Time (Yangon)"): dt.strftime("%a %d %b, %H:%M"),
            t("နိုင်ငံ", "Country"): e.get("country", ""),
            "Event": title,
            t("အရေးကြီးမှု", "Impact"): impact_label(e.get("impact", "")),
        })
    if hi_rows:
        st.write(t("📊 ဒီအပတ် အရေးကြီး Economic Data (Live)", "📊 This week's high-impact economic data (live)"))
        st.dataframe(pd.DataFrame(hi_rows), hide_index=True, use_container_width=True)
    upcoming = []
    for bank_en, bank_mm, dt_str, note in NEXT_RATE_DECISIONS:
        has_time = len(dt_str) > 10
        dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M" if has_time else "%Y-%m-%d").replace(tzinfo=YGN)
        if has_time and dt < now_ygn:
            continue
        if not has_time and dt.date() < now_ygn.date():
            continue
        upcoming.append({
            t("နေ့ရက် · အချိန် (Yangon)", "Date · Time (Yangon)"):
                dt.strftime("%a %d %b, %H:%M") if has_time else dt.strftime("%a %d %b"),
            t("ဗဟိုဘဏ်", "Central bank"): t(bank_mm, bank_en),
            t("မှတ်ချက်", "Note"): note,
            t("အရေးကြီးမှု", "Impact"): t("🔴 အရေးကြီး", "🔴 High — Important"),
        })
    if upcoming:
        st.write(t("📅 လာမယ့် Rate Decision များ", "📅 Upcoming rate decisions"))
        st.dataframe(pd.DataFrame(upcoming), hide_index=True, use_container_width=True)
    st.caption(t("အချိန်များအားလုံး Yangon Time ဖြစ်သည်။ Rate Decision ရက်စွဲများ 2026-11-30 မှာ ဗဟိုဘဏ်များ၏ တရားဝင် Calendar များမှ စစ်ပြီးသား — Fed (Dec 9, 14:00 ET), RBA (Dec 8), RBNZ + BoC (Dec 9), SNB (Dec 10), BoE + ECB (Dec 17), BoJ (Dec 18)။ 🔴 အရေးကြီးသော Event များက ဈေးကွက် အကြီးအကျယ် လှုပ်တတ်သည်။",
                 "All times are Yangon Time. Rate decision dates verified 2026-11-30 from the central banks' official calendars — Fed (Dec 9, 14:00 ET), RBA (Dec 8), RBNZ + BoC (Dec 9), SNB (Dec 10), BoE + ECB (Dec 17), BoJ (Dec 18). 🔴 High-impact events can move markets sharply."))

    if dxy_price is None and btc_price is None:
        st.warning(t("Live Data ဆွဲမရပါ — အင်တာနက် စစ်ပြီး စာမျက်နှာကို Refresh လုပ်ပါ။",
                     "Could not fetch live data — check your connection and refresh the page."))
    st.caption(t("အချိန်ကို Yangon Time ဖြင့် ပြထားပါတယ် — ", "Times shown in Yangon Time — ")
               + datetime.now().strftime("%Y-%m-%d %H:%M"))

    st.subheader(t("📰 အရေးကြီးသတင်း", "📰 Important News"))
    ncol1, ncol2 = st.columns(2)
    with ncol1:
        st.write(t("🪙 Crypto သတင်း", "🪙 Crypto News"))
        crypto_news = fetch_news("Bitcoin OR Ethereum OR crypto market", 4)
        if crypto_news:
            for title, src, when, link in crypto_news:
                st.markdown(f"- [{title}]({link})  \n  *{src} · {when}*")
        else:
            st.write(t("သတင်း ဆွဲမရပါ။", "Could not load news."))
    with ncol2:
        st.write(t("📈 Stocks & Fed သတင်း", "📈 Stocks & Fed News"))
        stock_news = fetch_news("stock market OR Federal Reserve OR Nvidia", 4)
        if stock_news:
            for title, src, when, link in stock_news:
                st.markdown(f"- [{title}]({link})  \n  *{src} · {when}*")
        else:
            st.write(t("သတင်း ဆွဲမရပါ။", "Could not load news."))

# ==========================================
# Daily education articles (Tab 4) — 30 short Burmese articles:
# 15 Trading Psychology + 15 Investing. One per day, rotating by
# day-of-year; Wai can also browse prev/next or pick any title.
# Each article: category, title, body paragraphs, takeaway, apply-to-Wai.
# ==========================================
EDU_ARTICLES = [
    {"cat": "🧠 Trading Psychology", "title": "အရှုံးကို Plan ရဲ့ အစိတ်အပိုင်းအဖြစ် လက်ခံပါ",
     "body": ["ကောင်းတဲ့ Setup တစ်ခုတောင် အမြဲတမ်း အနိုင်ရတာ မဟုတ်ပါဘူး။ Win Rate 50% ရှိတဲ့ System တစ်ခုမှာတောင် တစ်ပွဲချင်းစီကို ကြည့်ရင် ရှုံးတာက ပုံမှန်ပါ။ အရှုံးတစ်ပွဲက မင်းမှားလို့ မဟုတ်ဘူး — Probability ရဲ့ အစိတ်အပိုင်းပါ။",
              "ပြဿနာက အရှုံးကိုယ်တိုင်မဟုတ်ဘူး၊ အရှုံးကို လက်မခံနိုင်တာပါ။ အရှုံးကို လက်မခံရင် Stop-loss ကို ရွှေ့မယ်၊ Position ကို တိုးမယ်၊ ပြီးတော့ အရှုံးသေးသေးလေးက အရှုံးကြီး ဖြစ်သွားမယ်။",
              "Plan တစ်ခုကို တစ်ပွဲတည်းနဲ့ မဆုံးဖြတ်ပါနဲ့။ Trade 20 ပွဲလောက် Plan အတိုင်း လုပ်ပြီးမှ ပြန်သုံးသပ်ပါ။ အဲဒီမှာ Win Rate နဲ့ R:R က ပြောပြလိမ့်မယ်။"],
     "takeaway": "အရှုံးတစ်ပွဲက မှားယွင်းမှု မဟုတ်ဘူး — Plan ကောင်းကောင်း လုပ်ထားရင် အရှုံးက ကုန်ကျစရိတ်ပါ။",
     "apply": "Rule က 1% Risk ပဲ — ဥပမာ Account $1,000 ဆို တစ်ပွဲရှုံးရင် $10 ပဲ ဆုံးမယ်။ အဲဒါက ခံနိုင်တဲ့ ကုန်ကျစရိတ်ပါ။"},
    {"cat": "🧠 Trading Psychology", "title": "Revenge Trading — ရှုံးပြီး ပြန်လိုက်တာ",
     "body": ["ရှုံးပြီးပြီးချင်း စိတ်ထဲမှာ ပေါ်လာတဲ့ ပထမဆုံး အတွေးက \"ပြန်ယူရမယ်\" ဆိုတာပဲ။ အဲဒီစိတ်နဲ့ ဝင်တဲ့ Trade တွေက Plan မရှိ၊ Analysis မရှိ — ဒေါသနဲ့ ဝင်တာပါ။",
              "လေ့လာချက်တွေအရ Revenge Trade တွေရဲ့ အရှုံးနှုန်းက ပုံမှန် Trade ထက် များပါတယ်။ ဘာလို့လဲဆိုတော့ ဈေးကွက် ကို အနိုင်ယူဖို့ ကြိုးစားနေတာ မဟုတ်ဘူး၊ ကိုယ့်စိတ်ကို ဖြေသိမ့်ဖို့ ကြိုးစားနေတာမို့ပါ။",
              "ဖြေရှင်းနည်းက ရိုးရိုးလေးပါ — ရှုံးပြီးရင် 15 မိနစ် နားပါ။ Chart ကို ပိတ်ပါ။ ပြီးမှ Diary မှာ ဘာမှားလဲ ရေးပါ။ အရှုံး 2 ကြိမ် ပြည့်ရင် အဲဒီနေ့ ရပ်ပါ။"],
     "takeaway": "ရှုံးပြီးချင်း ဝင်တဲ့ Trade က Trade မဟုတ်ဘူး — Revenge ပါ။",
     "apply": "မင်းရဲ့ Rule — တစ်နေ့ အရှုံး 2 ကြိမ်ပြည့်ရင် ရပ်ပါ။ ဒီ Rule ကို ချိုးမိတဲ့ နေ့က အရှုံးအကြီးဆုံး နေ့ဖြစ်တတ်တယ်။"},
    {"cat": "🧠 Trading Psychology", "title": "FOMO — လွတ်သွားမှာကြောက်တဲ့ စိတ်",
     "body": ["ဈေးက တက်နေတာမြင်ပြီး \"မဝင်ရင် နောင်တရမယ်\" ဆိုတဲ့ စိတ်က FOMO ပါ။ ဒီစိတ်နဲ့ ဝင်တဲ့ Trade တွေက များသောအားဖြင့် အမြင့်ဆုံးနေရာမှာ ဝယ်မိပြီး၊ ပြီးတော့ ဈေးပြန်ကျချိန်မှာ ရောင်းမိတတ်တယ်။",
              "အမှန်တရားက — ဈေးကွက်မှာ Setup က နေ့တိုင်း ပေါ်ပါတယ်။ ဒီနေ့ လွတ်သွားတဲ့ Trade က နောက်ဆုံး Trade မဟုတ်ဘူး။ မနက်ဖြန်လည်း Setup အသစ် ရှိဦးမယ်။",
              "FOMO ကို နိုင်ဖို့ နည်းလမ်းက Checklist ပါ။ Setup က Checklist နဲ့ မကိုက်ရင် မဝင်ဘူး — ဈေး ဘယ်လောက်တက်နေနေ မဝင်ဘူး။ ဒီ စည်းကမ်းတစ်ခုတည်းက အရှုံးအများစုကို တားပေးတယ်။"],
     "takeaway": "လွတ်သွားတဲ့ Trade က ဆုံးရှုံးမှု မဟုတ်ဘူး — ဝင်လိုက်လို့ ရှုံးတဲ့ Trade ကမှ ဆုံးရှုံးမှုပါ။",
     "apply": "Tab 3 Daily Setup က Checklist ပြည့်စုံမှ ပြတယ် — Score မပြည့်ရင် မဝင်တာ အကောင်းဆုံးပါ။"},
    {"cat": "🧠 Trading Psychology", "title": "Overtrading — များလွန်းတဲ့ Trade",
     "body": ["Trade များများလုပ်လေ၊ အမြတ်များများရလေလို့ ထင်တတ်ကြတယ်။ တကယ်တော့ ဆန့်ကျင်ဘက်ပါ — Trade များလေ၊ Fee များလေ၊ စိတ်ပင်ပန်းလေ၊ အမှားများလေပါ။",
              "ပရော်ဖက်ရှင်နယ် Trader အများစုက တစ်နေ့ Trade 1–2 ပွဲပဲ လုပ်ပါတယ်။ ကျန်အချိန်ကို စောင့်တာ၊ လေ့လာတာ၊ ပြန်သုံးသပ်တာမှာ သုံးပါတယ်။",
              "Overtrading ရဲ့ လက္ခဏာက — Plan မရှိဘဲ ဝင်တာ၊ Setup မပြည့်ဘဲ ဝင်တာ၊ ပျင်းလို့ ဝင်တာ။ ဒီထဲက တစ်ခုခု ဖြစ်နေရင် Chart ကို ပိတ်ပြီး နားတာ ပိုကောင်းတယ်။"],
     "takeaway": "အရေအတွက်ထက် အရည်အချင်းပါ — Setup ကောင်းတစ်ပွဲက Setup မကောင်းတဲ့ ဆယ်ပွဲထက် ပိုကောင်းတယ်။",
     "apply": "မင်းရဲ့ Rule — တစ်နေ့ အများဆုံး 1 Trade။ ဒီ Rule က Overtrading ကို အလိုလို တားပေးတယ်။"},
    {"cat": "🧠 Trading Psychology", "title": "စိတ်ရှည်ခြင်း — စောင့်နိုင်မှ အနိုင်ရတယ်",
     "body": ["Trading မှာ အခက်ဆုံးအလုပ်က ဝယ်တာ၊ ရောင်းတာ မဟုတ်ဘူး — စောင့်တာပါ။ Setup မပေါ်သေးဘဲ လက်ကို ထိန်းထားရတာ၊ ဈေးက ကိုယ့် Zone ကို ရောက်လာတဲ့အထိ စောင့်ရတာပါ။",
              "စိတ်မရှည်တဲ့ Trader က ဈေးကို လိုက်တယ် — ဈေးတက်ရင် လိုက်ဝယ်တယ်၊ ဈေးကျရင် လိုက်ရောင်းတယ်။ စိတ်ရှည်တဲ့ Trader က ဈေးကို သူ့ဆီ လာအောင် စောင့်တယ်။",
              "စောင့်နေချိန်မှာ ဘာလုပ်ရမလဲ — Chart ကို ပိတ်ထားပါ၊ Diary ပြန်ဖတ်ပါ၊ မနက်ဖြန် Plan ကို ကြိုရေးပါ။ စောင့်နေတာကိုလည်း အလုပ်တစ်ခု အဖြစ် သတ်မှတ်ပါ။"],
     "takeaway": "ဈေးကွက်မှာ ပိုက်ဆံရတာ Trade လုပ်လို့မဟုတ်ဘူး — မှန်တဲ့ အချိန်ကို စောင့်နိုင်လို့ပါ။",
     "apply": "Tab 3 က Setup မရှိတဲ့နေ့က \"မဝင်ပါနဲ့\" လို့ ပြောတယ် — အဲဒါကို လိုက်နာနိုင်တာကိုက စိတ်ရှည်ခြင်းပဲ။"},
    {"cat": "🧠 Trading Psychology", "title": "စည်းကမ်း — Plan ရေးပြီးမှ Trade လုပ်ပါ",
     "body": ["Plan မရှိတဲ့ Trade က လောင်းကစားနဲ့ မခြားပါဘူး။ ဘယ်ဈေးမှာ ဝင်မယ်၊ Stop-loss ဘယ်မှာထားမယ်၊ Take-profit ဘယ်မှာယူမယ် — ဒါတွေ မရေးဘဲ ဝင်ရင် စိတ်ခံစားမှုက ဆုံးဖြတ်ချက်ကို ယူသွားလိမ့်မယ်။",
              "Plan ကောင်းတစ်ခုက စာတစ်မျက်နှာတောင် မလိုပါဘူး — ၅ ကြောင်းလောက်နဲ့ လုံလောက်တယ်။ Entry, SL, TP, Risk %, ဘာကြောင့် ဒီ Trade ကို ယူရသလဲ — ဒါပဲ။",
              "Plan ကို ဝင်ခင် ရေးပါ၊ ဝင်ပြီးမှ မရေးပါနဲ့။ ဝင်ပြီးမှ ရေးတဲ့ Plan က ကိုယ့်ဆုံးဖြတ်ချက်ကို ကာကွယ်ဖို့ ရေးတာဖြစ်သွားတတ်တယ်။"],
     "takeaway": "Plan the trade, then trade the plan — Plan အတိုင်း မလုပ်နိုင်ရင် Plan ကို မယုံကြည်လို့ပါ။",
     "apply": "Trade မလုပ်ခင် Tab 4 က Checklist 7 ချက်ကို ဖြည့်ပါ — Discipline Score 100% ရမှ ဝင်ပါ။"},
    {"cat": "🧠 Trading Psychology", "title": "Process vs Outcome — ရလဒ်ထက် လုပ်ငန်းစဉ်ကို ကြည့်ပါ",
     "body": ["Plan အတိုင်း လုပ်ပြီး ရှုံးသွားတဲ့ Trade က \"မှားတဲ့ Trade\" မဟုတ်ဘူး။ ကံကောင်းလို့ အနိုင်ရသွားတဲ့ Trade က \"မှန်တဲ့ Trade\" မဟုတ်ဘူး။ တစ်ပွဲချင်းစီရဲ့ ရလဒ်က ကံနဲ့ ဆိုင်တယ်။",
              "ပရော်ဖက်ရှင်နယ်တွေက တစ်ပွဲချင်းကို မဆုံးဖြတ်ဘူး — Trade 20–30 ပွဲစာကို စုပြီး ဆုံးဖြတ်တယ်။ Process မှန်ရင် ရလဒ်က နောက်က လိုက်လာလိမ့်မယ်။",
              "ကိုယ့်ကိုယ်ကို မေးရမယ့် မေးခွန်းက \"အနိုင်ရလား\" မဟုတ်ဘူး — \"Plan အတိုင်း လုပ်ခဲ့လား\" ပါ။ ဒီမေးခွန်းကို မှန်မှန်ဖြေနိုင်ရင် တိုးတက်နေပြီ။"],
     "takeaway": "ရလဒ်ကို ထိန်းချုပ်လို့ မရဘူး — Process ကိုပဲ ထိန်းချုပ်လို့ ရတယ်။",
     "apply": "Diary မှာ တစ်ပွဲချင်းစီကို \"Plan အတိုင်း လုပ်ခဲ့လား\" ဆိုတာပါ ရေးမှတ်ပါ။"},
    {"cat": "🧠 Trading Psychology", "title": "Confirmation Bias — ကိုယ့်အမြင်နဲ့ ကိုက်တာပဲ ရှာတာ",
     "body": ["Long ဝင်ချင်နေရင် Bullish သတင်းပဲ မြင်တယ်၊ Bearish သတင်းကို မမြင်ချင်ဘူး။ ဒါက Confirmation Bias — ကိုယ့်အမြင်ကို ထောက်ခံတာပဲ ရှာဖွေတဲ့ ဦးနှောက်ရဲ့ အလေ့အထပါ။",
              "အန္တရာယ်က ကိုယ့် Analysis မှားနေတာကို မမြင်တော့ဘူး။ Chart မှာ Bearish သင်္ကေတ ပေါ်နေတာတောင် \"ခဏပဲ\" လို့ ဖြေသိမ့်မိတတ်တယ်။",
              "ဖြေရှင်းနည်းက — Trade မဝင်ခင် \"ဒီ Trade မှားနေနိုင်တဲ့ အကြောင်းရင်း 3 ခု\" ကို ကိုယ့်ကိုယ်ကို ရေးခိုင်းပါ။ တစ်ခုမှ မရေးနိုင်ရင် အဲဒါ Bias ဖြစ်နေပြီ။"],
     "takeaway": "ကိုယ့်အမြင်ကို ဆန့်ကျင်တဲ့ သက်သေကို ရှာပါ — အဲဒါက Analysis ကို အားကောင်းစေတယ်။",
     "apply": "Tab 3 က PA Checklist ၇ ချက်ကို အတိအကျ စစ်ပါ — Checklist ရလဒ်နဲ့ ကိုယ့်အမြင် ကွဲရင် Checklist ကို ယုံပါ။"},
    {"cat": "🧠 Trading Psychology", "title": "Anchoring — ဝယ်ဈေးကို စွဲလမ်းတာ",
     "body": ["\"$60,000 မှာ ဝယ်ထားတာ၊ $60,000 ပြန်ရောက်မှ ရောင်းမယ်\" — ဒီအတွေးက Anchoring ပါ။ ဈေးကွက်က မင်းဝယ်တဲ့ ဈေးကို မသိဘူး၊ ဂရုလည်း မစိုက်ဘူး။",
              "ဝယ်ဈေးကို စွဲလမ်းရင် ရှုံးနေတဲ့ Position ကို ကြာကြာကိုင်ထားမိတယ်။ \"ပြန်တက်လာမယ်\" ဆိုပြီး စောင့်ရင်း အရှုံးက ကြီးသွားတယ်။",
              "ဈေးကွက်ကို အခုလက်ရှိ ဈေးနဲ့ပဲ ဆုံးဖြတ်ပါ။ \"အခု ဒီဈေးမှာ ဝယ်မလား\" လို့ မေးပါ။ အဖြေက No ဆိုရင် ကိုင်ထားစရာ အကြောင်း မရှိဘူး။"],
     "takeaway": "ဈေးကွက်က မင်းရဲ့ Entry ကို မမှတ်မိဘူး — မင်းလည်း မမှတ်ထားနဲ့။",
     "apply": "Limit Order မထိသေးရင် မထိသေးဘူးလို့ပဲ မှတ်ပါ — ဈေးက ကိုယ့် Order ဈေးကို \"ပြန်လာပေးရမယ်\" လို့ တာဝန်မရှိဘူး။"},
    {"cat": "🧠 Trading Psychology", "title": "လောဘ — TP ရောက်ရင် Profit ယူပါ",
     "body": ["Target ရောက်ပြီး အမြတ်ရနေတာကို \"နောက်ထပ် တက်ဦးမယ်\" ဆိုပြီး မယူဘဲ စောင့်တာ လောဘပါ။ ဈေးက ပြန်ကျသွားရင် အမြတ်က ပျောက်သွားတယ်၊ ပြီးတော့ \"စောစော ယူခဲ့ရမှာ\" ဆိုတဲ့ နောင်တကျန်တယ်။",
              "Plan ထဲမှာ TP ကို ရေးထားရင် TP ရောက်တာနဲ့ ယူပါ။ ဈေးက ဆက်တက်သွားရင် ကိစ္စမရှိဘူး — Plan အတိုင်း အမြတ်ရခဲ့ပြီ။",
              "နည်းလမ်းတစ်ခုက Partial Profit — TP1 မှာ တစ်ဝက်ယူ၊ ကျန်တစ်ဝက်ကို ဆက်ထားတာ။ အမြတ်လည်း ရတယ်၊ ဆက်တက်ရင်လည်း ပါတယ်ပေါ့။"],
     "takeaway": "အမြတ်ယူတာ ဘယ်တော့မှ မမှားဘူး — မှားတာက အမြတ်ကို လောဘနဲ့ ဆုံးရှုံးတာပါ။",
     "apply": "Lot Size Calculator မှာ TP ထည့်ရင် R:R ကို ပြတယ် — 1:2 ပြည့်တဲ့ TP ကို ရေးပြီး ရောက်ရင် ယူပါ။"},
    {"cat": "🧠 Trading Psychology", "title": "ကြောက်စိတ် — SL ကြောက်လို့ မဝင်တာ၊ စောစောထွက်တာ",
     "body": ["ကြောက်စိတ်က နှစ်မျိုးရှိတယ် — ရှုံးမှာကြောက်တာ (မဝင်ရဲဘူး) နဲ့ အမြတ်ပျောက်မှာကြောက်တာ (စောစောထွက်တယ်)။ နှစ်မျိုးလုံးက Plan ကို ဖျက်တယ်။",
              "ကြောက်စိတ်ရဲ့ အရင်းခံက Risk ကြီးလွန်းတာပါ။ Risk က Account ရဲ့ 1% ပဲဆိုရင် ရှုံးလည်း ခံနိုင်တယ် — ကြောက်စရာ မရှိဘူး။ Risk 10% ဆိုရင်တော့ ဘယ်သူမဆို ကြောက်မယ်။",
              "Position Size ကို လျှော့လိုက်တာနဲ့ ကြောက်စိတ်က သူ့အလိုလို လျော့သွားတယ်။ ကြောက်နေရင် Size ကြီးနေလို့ဆိုတာ သတိရပါ။"],
     "takeaway": "ကြောက်စိတ်ကို နိုင်ဖို့ ဆေးက Position Size သေးသေးပါ။",
     "apply": "Risk 1% ဆိုတာ နည်းတယ် — ဥပမာ Account $1,000 ဆို $10 ပဲ။ ဒီလောက် သေးတဲ့ Risk ဆိုရင် ကြောက်စရာ မရှိဘူး။"},
    {"cat": "🧠 Trading Psychology", "title": "Diary ရေးခြင်း — မင်းရဲ့ အကောင်းဆုံး ဆရာက မှတ်တမ်း",
     "body": ["Trade တိုင်း ဘာကြောင့် ဝင်တယ်၊ ဘယ်လို ထွက်တယ် ဆိုတာ ရေးမှတ်ထားရင် 1 လအကြာမှာ ပုံစံတစ်ခု ပေါ်လာတယ် — \"ငါက FOMO နဲ့ ဝင်တဲ့ Trade တွေ အရှုံးများတယ်\" ဆိုတာမျိုး။",
              "မှတ်တမ်းမရှိရင် အမှားကို ထပ်ခါထပ်ခါ လုပ်မိတယ်၊ ဒါပေမယ့် ကိုယ်မှားနေမှန်း မသိဘူး။ မှတ်တမ်းရှိရင် အမှားက မျက်စိရှေ့မှာ ပေါ်လာတယ်။",
              "ရေးရတာ ရိုးရိုးလေးပါ — Entry, SL, TP, ဘာကြောင့် ဝင်တယ်၊ ရလဒ် ဘာလဲ၊ ဘာသင်ခန်းစာရလဲ။ 5 ကြောင်းပဲ။ Trade တစ်ပွဲကို 2 မိနစ်ပဲ ကြာတယ်။"],
     "takeaway": "မှတ်တမ်းမရှိတဲ့ Trader က အမှားကို ထပ်လုပ်တယ် — မှတ်တမ်းရှိတဲ့ Trader က အမှားကို ပြင်တယ်။",
     "apply": "Trading Diary မှာ တစ်ပွဲချင်းစီ ရေးပါ — တနင်္ဂနွေမှာ ပြန်ဖတ်ပြီး ထပ်နေတဲ့ အမှားကို ရှာပါ။"},
    {"cat": "🧠 Trading Psychology", "title": "Break ယူခြင်း — ပင်ပန်းနေချိန် Trade မလုပ်ပါနဲ့",
     "body": ["ဆုံးဖြတ်ချက်ဆိုတာ စွမ်းအင်လိုတယ်။ Trade တွေ ဆက်တိုက်လုပ်တာ၊ Chart ကို နာရီပေါင်းများစွာ ကြည့်တာ၊ အရှုံးတွေ ဆက်တိုက်ရတာက ဦးနှောက်ကို ပင်ပန်းစေတယ်။ ပင်ပန်းလာရင် ဆုံးဖြတ်ချက်တွေ မှားလာတယ်။",
              "ပရော်ဖက်ရှင်နယ် Trader တွေတောင် အရှုံး 2 ကြိမ် ပြည့်ရင် ရပ်ကြတယ်။ အိပ်ရေးပျက်ရင် Trade မလုပ်ဘူး။ စိတ်ရှုပ်နေရင် Chart ကို မဖွင့်ဘူး။",
              "Break ယူတာက အချိန်ဖြုန်းတာ မဟုတ်ဘူး — Capital ကို ကာကွယ်တာပါ။ မနက်ဖြန်လည်း ဈေးကွက်က ရှိနေဦးမယ်။"],
     "takeaway": "ပင်ပန်းနေတဲ့ Trader က ဆုံးဖြတ်ချက်မှားတယ် — နားတာက Strategy တစ်မျိုးပါ။",
     "apply": "အရှုံး 2 ကြိမ်ပြည့်ရင် ရပ်ပါ — အဲဒီ Rule က မင်းရဲ့ Capital ကို ကာကွယ်ပေးတဲ့ Rule ပါ။"},
    {"cat": "🧠 Trading Psychology", "title": "အသေးစား အနိုင်များ — Home Run ထက် Consistency",
     "body": ["Trader အသစ်တွေက တစ်ပွဲတည်း အမြတ်ကြီးရဖို့ လိုက်တယ်။ ဒါပေမယ့် ရေရှည် အနိုင်ရတဲ့ Trader တွေက အမြတ်သေးသေးလေးတွေကို ထပ်ခါထပ်ခါ ရယူသွားတာပါ။",
              "R:R 1:2 နဲ့ Win Rate 40% ရှိရင် Trade 10 ပွဲမှာ 4 ပွဲနိုင်၊ 6 ပွဲရှုံး — ဒါပေမယ့် စုစုပေါင်း အမြတ်ထွက်တယ်။ သင်္ချာက ဒီလိုပဲ အလုပ်လုပ်တယ်။",
              "တစ်ပွဲချင်းစီကို Home Run ရိုက်ဖို့ မကြိုးစားပါနဲ့။ Plan အတိုင်း သေးသေးလေး မှန်မှန်နိုင်သွားတာ ရေရှည်မှာ ပိုအကျိုးရှိတယ်။"],
     "takeaway": "Trading က Sprint မဟုတ်ဘူး — Marathon ပါ။ မှန်မှန်လေးနိုင်သွားတာက အနိုင်ပါ။",
     "apply": "Account သေးသေးလေးကနေ ပြန်တည်ဆောက်နေရင် — တစ်ပွဲကို Risk 1% နဲ့ မှန်မှန်နိုင်သွားရင် Account က တဖြည်းဖြည်း ကြီးလာမယ်။"},
    {"cat": "🧠 Trading Psychology", "title": "ဈေးကွက်ကို အပြစ်မတင်ပါနဲ့ — တာဝန်ယူပါ",
     "body": ["\"ဈေးကွက်က ငါ့ SL ကို လိုက်ရိုက်တယ်\" — ဒီအတွေးက အမှားကို ဈေးကွက်ဆီ လွှဲချတာပါ။ ဈေးကွက်က ဘယ်သူ့ကိုမှ လိုက်မရိုက်ဘူး၊ မင်းရဲ့ SL ဘယ်မှာလဲဆိုတာလည်း မသိဘူး။",
              "တာဝန်ယူတာက နာကျင်တယ်၊ ဒါပေမယ့် အားကောင်းတယ်။ \"ငါ့ Plan မှားတယ်\" ဆိုရင် Plan ကို ပြင်လို့ရတယ်။ \"ဈေးကွက် မှားတယ်\" ဆိုရင် ဘာမှ ပြင်လို့မရဘူး။",
              "ရှုံးတိုင်း မေးပါ — \"ငါ ဘာမှားလဲ\"။ အဖြေကို Diary မှာ ရေးပါ။ အဲဒီမေးခွန်းကို မှန်မှန်မေးတဲ့ Trader ပဲ တိုးတက်တယ်။"],
     "takeaway": "ဈေးကွက်ကို အပြစ်တင်တဲ့ Trader က ဘယ်တော့မှ မတိုးတက်ဘူး — ကိုယ့်ကိုယ်ကို ပြင်တဲ့ Trader ပဲ တိုးတက်တယ်။",
     "apply": "ရှုံးတဲ့ Trade တိုင်း Diary မှာ \"ဘာမှားလဲ\" ဆိုတာ တစ်ကြောင်းရေးပါ။"},
    {"cat": "💰 Investing", "title": "Compounding — အတိုးအပေါ် အတိုး",
     "body": ["Compounding ဆိုတာ အမြတ်ကနေ ထပ်ပြီး အမြတ်ရတာပါ။ တစ်နှစ်ကို 10% ရတယ်ဆိုပါစို့ — ပထမနှစ် $100 က $110 ဖြစ်တယ်၊ ဒုတိယနှစ်မှာ $110 ရဲ့ 10% = $11 ရတယ်။ အချိန်ကြာလေ၊ အရှိန်များလေပါ။",
              "Compounding ရဲ့ အဓိက လောင်စာက အချိန်ပါ။ $100 ကို တစ်လ $10 ထပ်ထည့်ပြီး နှစ် 20 လောက် ထားရင် ရလဒ်က အံ့သြစရာကောင်းတယ်။ စောစောစလေ၊ ပိုကောင်းလေပါ။",
              "ဒါကြောင့် နေ့တိုင်း $1 လောက် ပုံမှန် စုပေးတာက အရေးကြီးတယ် — ပမာဏသေးပေမယ့် အချိန်က အရှည်ကြီး ရှိတယ်။"],
     "takeaway": "Compounding မှာ အရေးကြီးဆုံးက ဘယ်လောက်များများ ထည့်တာမဟုတ်ဘူး — ဘယ်လောက် စောစောစပြီး ဘယ်လောက် ကြာကြာ ဆက်လုပ်တာပါ။",
     "apply": "ဥပမာ — တစ်နေ့ $1, Coin အမျိုးမျိုး ခွဲပြီး DCA လုပ်ထားရင် အချိန်နဲ့ Compound ဖြစ်သွားမယ်။"},
    {"cat": "💰 Investing", "title": "DCA — ပျမ်းမျှဈေးနဲ့ ဝယ်ခြင်း",
     "body": ["DCA (Dollar-Cost Averaging) ဆိုတာ ပုံမှန်ငွေပမာဏကို ပုံမှန်အချိန်မှာ ဝယ်တာပါ။ ဈေးကျချိန်မှာ များများရတယ်၊ ဈေးတက်ချိန်မှာ နည်းနည်းရတယ် — ပျမ်းမျှဈေးက သူ့အလိုလို ညီသွားတယ်။",
              "DCA ရဲ့ အကြီးမားဆုံး အကျိုးက စိတ်ပိုင်းဆိုင်ရာပါ — \"အခု ဝယ်ရမလား၊ စောင့်ရမလား\" ဆိုတဲ့ ဆုံးဖြတ်ချက်ကို နေ့တိုင်း လုပ်စရာ မလိုတော့ဘူး။ Plan အတိုင်း အလိုလို ဝယ်သွားတယ်။",
              "DCA က ဈေးအနိမ့်ဆုံးကို ဖမ်းဖို့ မဟုတ်ဘူး — ဈေးအမြင့်ဆုံးမှာ ဝယ်မိဖို့ ကာကွယ်ဖို့ပါ။ ရေရှည် Investor အတွက် အရိုးရှင်းဆုံး၊ အထိရောက်ဆုံး နည်းလမ်းတစ်ခု။"],
     "takeaway": "DCA က ဈေးကို ခန့်မှန်းဖို့ မဟုတ်ဘူး — ခန့်မှန်းစရာ မလိုအောင် လုပ်ဖို့ပါ။",
     "apply": "နေ့တိုင်း $1 DCA လုပ်ထားရင် ဈေးတက်တက် ကျကျက် အလိုလို ဝယ်သွားတယ် — ဒါက DCA ရဲ့ ဥပမာအကောင်းဆုံးပဲ။"},
    {"cat": "💰 Investing", "title": "Diversification — တစ်ခုတည်းမှာ အကုန်မထည့်ပါနဲ့",
     "body": ["\"ဥအားလုံးကို ခြင်းတောင်းတစ်ခုတည်းမှာ မထည့်ပါနဲ့\" — ဒါက Diversification ရဲ့ အခြေခံပါ။ Asset တစ်ခုတည်း ကျသွားရင် အကုန်လုံး ဆုံးရှုံးမယ်။",
              "Diversification ဆိုတာ မတူတဲ့ Asset တွေ ခွဲထားတာပါ — Crypto, Stock, Gold, Cash စသဖြင့်။ တစ်ခုကျရင် နောက်တစ်ခုက ထိန်းပေးတယ်။",
              "ဒါပေမယ့် အလွန်အကျွံ ခွဲတာလည်း မကောင်းဘူး — ဘာကိုင်ထားမှန်း မသိတော့ဘူး။ 4–6 မျိုး လောက်က လုံလောက်တယ်။"],
     "takeaway": "Diversification က အမြတ်ကို မတိုးစေဘူး — ဒါပေမယ့် အရှုံးကို ထိန်းပေးတယ်။",
     "apply": "Coin အမျိုးမျိုး ခွဲပြီး DCA လုပ်ထားတာ — ဥပမာ BTC 50% / ETH 30% / SOL 20% လို။ ဒါက Diversification ပဲ။"},
    {"cat": "💰 Investing", "title": "Risk vs Return — အမြတ်များချင်ရင် Risk များတယ်",
     "body": ["Return များတဲ့ Investment တိုင်းမှာ Risk များတယ်။ \"Risk မရှိ၊ Return များ\" ဆိုတာ လိမ်ညာမှုပဲ — အဲဒီလို ပြောတဲ့သူကို သတိထားပါ။",
              "အရေးကြီးတာက Risk ကို အရင် နားလည်ဖို့ပါ။ Crypto က တစ်နှစ်အတွင်း 50% ကျလည်း ရတယ်၊ တက်လည်း ရတယ်။ ဒါကို လက်ခံနိုင်မှ Crypto မှာ Invest လုပ်ပါ။",
              "Risk ကို လျှော့ဖို့ နည်းလမ်းတွေရှိတယ် — အချိန်ရှည်ထားတာ (Long-term), ခွဲထားတာ (Diversification), ကိုယ် ဆုံးရှုံးနိုင်တဲ့ ငွေပဲ ထည့်တာ။"],
     "takeaway": "Return ကို မမေးခင် Risk ကို အရင်မေးပါ — \"အဆိုးဆုံး ဘာဖြစ်နိုင်လဲ\"။",
     "apply": "Trading Account မှာ Risk 1% Rule က Risk ကို ထိန်းတဲ့နည်းပဲ — Invest လုပ်ရင်လည်း ဒီစိတ်နဲ့ လုပ်ပါ။"},
    {"cat": "💰 Investing", "title": "Time in the Market — ဈေးကို ခန့်မှန်းဖို့ မကြိုးစားပါနဲ့",
     "body": ["\"ဈေးကျမှ ဝယ်မယ်\" ဆိုပြီး စောင့်နေတဲ့သူတွေ များတယ်။ ပြဿနာက ဈေးအနိမ့်ဆုံးကို ဘယ်သူမှ မသိဘူး။ စောင့်နေရင်း ဈေးက တက်သွားရင် ဝင်ဖို့ ပိုခက်သွားတယ်။",
              "လေ့လာချက်တွေအရ ဈေးကွက်မှာ အကောင်းဆုံး 10 ရက်ကို လွတ်သွားရင် ရေရှည် Return က ထက်ဝက် ကျော်လျော့သွားတတ်တယ်။ အကောင်းဆုံးရက်တွေက များသောအားဖြင့် အဆိုးဆုံးရက်တွေရဲ့ အနားမှာ ရှိတယ်။",
              "Timing the market ထက် Time in the market က ပိုအရေးကြီးတယ် — ဈေးကွက်ထဲမှာ ကြာကြာနေတာ၊ ပုံမှန်ဝယ်သွားတာက ခန့်မှန်းတာထက် ပိုကောင်းတယ်။"],
     "takeaway": "ဈေးကွက်ကို အချိန်ကိုက် ဖမ်းဖို့ မကြိုးစားပါနဲ့ — ဈေးကွက်ထဲမှာ အချိန်ကြာကြာ နေပါ။",
     "apply": "နေ့တိုင်း DCA ဝယ်သွားတာက Time in the market ရဲ့ ဥပမာပဲ — ဈေးကို မခန့်မှန်းဘူး။"},
    {"cat": "💰 Investing", "title": "Emergency Fund အရင် — Invest မလုပ်ခင်",
     "body": ["Invest မလုပ်ခင် ပထမဆုံး လုပ်ရမှာက Emergency Fund စုတာပါ — 3–6 လ အသုံးစရိတ်စာ ငွေကို လက်လှမ်းမီတဲ့ နေရာမှာ ထားပါ။",
              "Emergency Fund မရှိဘဲ Invest လုပ်ရင် အရေးပေါ် ငွေလိုတဲ့အခါ Invest ကို ဈေးကျနေချိန်မှာ ရောင်းထုတ်ရမယ်။ အဲဒါက အရှုံးအကြီးဆုံး ဖြစ်တတ်တယ်။",
              "Emergency Fund က အမြတ်မပေးဘူး၊ ဒါပေမယ့် အိပ်ပျော်စေတယ်။ Invest လုပ်တာ စိတ်အေးအေး လုပ်နိုင်ဖို့ အခြေခံအုတ်မြစ်ပါ။"],
     "takeaway": "Emergency Fund က Investment မဟုတ်ဘူး — ဒါပေမယ့် Investment ကို ကာကွယ်ပေးတဲ့ အရာပါ။",
     "apply": "တစ်နေ့ $1 လောက် DCA လုပ်တာက Emergency Fund ကို မထိခိုက်တဲ့ ပမာဏပါ — ဒီလို ခွဲထားတာက မှန်တယ်။"},
    {"cat": "💰 Investing", "title": "Inflation — ငွေကို ထားထားရုံနဲ့ တန်ဖိုးကျတယ်",
     "body": ["ငွေကို အိမ်မှာ ထားထားရင် အရေအတွက် မလျော့ဘူး၊ ဒါပေမယ့် တန်ဖိုးကျတယ်။ ဈေးနှုန်းတွေ တက်လာရင် အရင်က $100 နဲ့ ဝယ်လို့ရတာ အခု $110 ဖြစ်သွားတယ်။ ဒါက Inflation ပါ။",
              "Inflation က တစ်နှစ်ကို 3% ဆိုရင် 10 နှစ်အကြာမှာ ငွေရဲ့ တန်ဖိုးက 25% လောက် လျော့သွားတယ်။ ဘဏ်အတိုး 1% ပဲ ရရင် တကယ်တော့ ရှုံးနေတာ။",
              "ဒါကြောင့် Invest လုပ်တာက \"ပိုက်ဆံများချင်လို့\" မဟုတ်ဘူး — \"ငွေတန်ဖိုး မကျအောင်\" လုပ်တာပါ။ ရည်ရွယ်ချက်က ကာကွယ်ဖို့က အရင်ပါ။"],
     "takeaway": "ငွေကို မသုံးဘဲ ထားတာလည်း Risk တစ်မျိုးပါ — Inflation Risk။",
     "apply": "မြန်မာကျပ်ငွေနဲ့ ထားတာထက် BTC/ETH လို Asset တွေမှာ DCA လုပ်ထားတာ ရေရှည်မှာ တန်ဖိုး ထိန်းနိုင်ခြေ ပိုများတယ်။"},
    {"cat": "💰 Investing", "title": "Long-Term Mindset — 5–10 နှစ် ကြည့်ပါ",
     "body": ["တစ်ရက်၊ တစ်ပတ် ဈေးအတက်အကျက ဆူညံသံပါ။ 5–10 နှစ် ကြည့်ရင် ဈေးကွက်က အထက်ကို တက်တဲ့ လမ်းကြောင်းရှိတယ် — အတက်အကျ ရှိပေမယ့်။",
              "Long-term Investor က ဈေးကျတာ ကြောက်စရာ မဟုတ်ဘူး — ဈေးကျချိန်က ဝယ်ဖို့ အခွင့်အရေးလို့ မြင်တယ်။ ဒါက DCA နဲ့ တွဲရင် ပိုအစွမ်းထက်တယ်။",
              "စိတ်ကို ရေရှည်ထားဖို့ နည်းလမ်းက Chart ကို နေ့တိုင်း မကြည့်ဖို့ပါ။ DCA လုပ်ထားရင် တစ်ပတ်တစ်ခါ၊ တစ်လတစ်ခါ ကြည့်ရုံနဲ့ လုံလောက်တယ်။"],
     "takeaway": "ဈေးကွက်ရဲ့ ဆူညံသံကို လျစ်လျူရှုနိုင်မှ ရေရှည် အနိုင်ရတယ်။",
     "apply": "DCA Plan ကို 1 နှစ် လောက် စွဲစွဲမြဲမြဲ လုပ်ထားတာ — ဒါက Long-term Mindset ရဲ့ အစပဲ။"},
    {"cat": "💰 Investing", "title": "ETF / Index Fund အခြေခံ — S&P 500 ဆိုတာ ဘာလဲ",
     "body": ["S&P 500 ဆိုတာ အမေရိကန်ရဲ့ ကုမ္ပဏီကြီး 500 ရဲ့ စုပေါင်းဈေးပါ။ S&P 500 Index Fund ဝယ်တာက ကုမ္ပဏီ 500 လုံးကို တစ်ပြိုင်တည်း ပိုင်သလို ဖြစ်တယ်။",
              "Index Fund ရဲ့ အားသာချက်က စရိတ်သက်သာပြီး Diversification အလိုလို ရတာပါ။ Fund Manager ကို ငွေပေးပြီး Stock ရွေးစရာ မလိုဘူး — Index အတိုင်း လိုက်သွားတယ်။",
              "သမိုင်းအရ S&P 500 က တစ်နှစ်ကို ပျမ်းမျှ 10% လောက် ပြန်ပေးတယ် (အတက်အကျ ရှိတယ်)။ Stock တစ်ခု ရွေးတာထက် Index ဝယ်တာက Risk နည်းတယ်။"],
     "takeaway": "Stock တစ်ခု ရွေးရတာ ခက်ရင် Index ကို ဝယ်ပါ — ဈေးကွက်တစ်ခုလုံးကို ဝယ်တာပါ။",
     "apply": "SPCX ဆိုတာ S&P 500 မဟုတ်ပါ — SpaceX ရဲ့ Perp ပါ။ S&P 500 Index ကို ကြည့်ချင်ရင် Tab 2 မှာ သီးသန့် ပြထားပါတယ်။"},
    {"cat": "💰 Investing", "title": "Dividend — အမြတ်ဝေစု ဆိုတာ",
     "body": ["Dividend ဆိုတာ ကုမ္ပဏီက အမြတ်ထဲက အစုရှယ်ယာရှင်တွေကို ဝေပေးတဲ့ ငွေပါ။ Stock ကို ကိုင်ထားရုံနဲ့ တစ်နှစ် 2–4% လောက် ရတတ်တယ်။",
              "Dividend ကို ပြန်ဝယ်ထည့်ရင် (Reinvest) Compounding ဖြစ်တယ် — Dividend နဲ့ Share အသစ် ဝယ်တယ်၊ Share အသစ်က Dividend ထပ်ပေးတယ်။",
              "Dividend Stock တွေက ဈေးကျချိန်မှာ ထိန်းပေးတတ်တယ် — ဘာလို့လဲဆိုတော့ Investor တွေက Dividend ကြောင့် ရောင်းဖို့ တွန့်ဆုတ်တယ်။"],
     "takeaway": "Dividend က ဈေးတက်မှ အမြတ်ရတာမဟုတ်ဘူး — ကိုင်ထားရုံနဲ့ ဝင်ငွေရတာပါ။",
     "apply": "ရေရှည် Portfolio တစ်ခုမှာ Dividend ပေးတဲ့ Asset တွေ ပါရင် ဈေးကျချိန်လည်း ဝင်ငွေ ဆက်ရတယ်။"},
    {"cat": "💰 Investing", "title": "Asset Allocation — အသက်နဲ့ Risk အလိုက် ခွဲဝေခြင်း",
     "body": ["Asset Allocation ဆိုတာ ပိုက်ဆံကို Stock, Bond, Gold, Cash စသဖြင့် ဘယ်လို ခွဲထားမလဲ ဆိုတာပါ။ ခွဲဝေမှုက Portfolio ရဲ့ အရှုံးအမြတ်ကို အဆုံးအဖြတ်ပေးတယ်။",
              "အသက်ငယ်ရင် Risk များတဲ့ Asset (Stock, Crypto) ကို များများ ထားနိုင်တယ် — အချိန်ရှည်ရှိလို့ ဈေးကျလည်း ပြန်စောင့်နိုင်တယ်။ အသက်ကြီးရင် Bond, Cash လို တည်ငြိမ်တာကို များများ ထားသင့်တယ်။",
              "ရိုးရှင်းတဲ့ Rule တစ်ခုက \"100 − အသက် = Stock %\" ပါ။ အသက် 30 ဆို Stock 70%, Bond/Cash 30% — ဒါက လမ်းညွှန်သာ၊ အတိအကျ မဟုတ်ဘူး။"],
     "takeaway": "ဘာဝယ်ရမလဲဆိုတာထက် ဘယ်လို ခွဲထားရမလဲဆိုတာ ပိုအရေးကြီးတယ်။",
     "apply": "အသက်ငယ်တဲ့သူက အချိန် အရှည်ကြီး ရှိလို့ Risk များတဲ့ Plan ကို လုပ်နိုင်တယ် — အသက်ကြီးတဲ့သူကျတော့ Risk နည်းတဲ့ Plan ပဲ သင့်တော်တယ်။"},
    {"cat": "💰 Investing", "title": "Panic Selling — ဈေးကျချိန် ရောင်းချခြင်း",
     "body": ["ဈေးကျလာရင် လူတိုင်းကြောက်တယ်။ \"ဒီထက် ပိုကျဦးမယ်\" ဆိုပြီး ရောင်းလိုက်တယ်။ ပြီးတော့ ဈေးပြန်တက်လာရင် \"စောစော ရောင်းမိတယ်\" ဆိုပြီး နောင်တရတယ်။",
              "သမိုင်းက ပြထားတယ် — ဈေးကွက် Crash တိုင်း ပြန်တက်တယ်။ 2008, 2020 Crash တွေပြီးမှာ ဈေးက အမြင့်သစ် ရောက်သွားတယ်။ ရောင်းလိုက်တဲ့သူက အရှုံးကို အတည်ပြုလိုက်တာပါ။",
              "Panic ကို နိုင်ဖို့ Plan ကြိုရှိရမယ် — ဈေးကျရင် ဘာလုပ်မလဲ ကြိုရေးထားပါ။ DCA လုပ်နေရင် ဈေးကျတာ ဝယ်ဖို့ အခွင့်အရေးလို့ မြင်ပါ။"],
     "takeaway": "ဈေးကျချိန် ရောင်းတာက အရှုံးကို အတည်ပြုတာပါ — Plan ရှိရင် Panic မဖြစ်ဘူး။",
     "apply": "ဥပမာ BTC 24% ကျခဲ့တဲ့ လမှာ DCA လုပ်နေသူက ဈေးသက်သက်သာသာနဲ့ ဝယ်သွားတယ်။"},
    {"cat": "💰 Investing", "title": "Cost of Waiting — စောင့်နေရတဲ့ ကုန်ကျစရိတ်",
     "body": ["\"ဈေးကျမှ ဝယ်မယ်\" ဆိုပြီး စောင့်နေတဲ့သူက ဈေးကျတာကို စောင့်ရင်း အချိန်ကုန်သွားတယ်။ အဲဒီအချိန်မှာ ဈေးက တက်နေရင် ဝယ်ဖို့ ပိုဈေးကြီးသွားတယ်။",
              "Perfect Entry ဆိုတာ မရှိဘူး။ ဈေးအနိမ့်ဆုံးကို ဖမ်းဖို့ ကြိုးစားတာက များသောအားဖြင့် ဈေးကွက်ထဲကို လုံးဝ မဝင်ဖြစ်တော့ဘူး။",
              "ဝင်ဖို့ ဆုံးဖြတ်ထားရင် အခု တစ်ဝက်ဝင်၊ ဈေးကျရင် တစ်ဝက်ထပ်ဝင် — ဒါက စောင့်နေတဲ့ ကုန်ကျစရိတ်ကို လျှော့ပေးတယ်။"],
     "takeaway": "မဝင်ဘဲ စောင့်နေတာလည်း ဆုံးဖြတ်ချက်တစ်မျိုးပါ — ပြီးတော့ အဲဒီဆုံးဖြတ်ချက်က ဈေးကြီးတတ်တယ်။",
     "apply": "DCA က Cost of Waiting ကို ဖြေရှင်းပေးတယ် — နေ့တိုင်း ဝယ်နေလို့ ဈေးကို စောင့်စရာ မလိုဘူး။"},
    {"cat": "💰 Investing", "title": "Rebalancing — ခွဲဝေမှု ပြန်ညှိခြင်း",
     "body": ["Portfolio ကို BTC 50% / ETH 30% / SOL 20% လို့ သတ်မှတ်ထားရင် အချိန်ကြာလာတော့ BTC တက်သွားလို့ 60% ဖြစ်သွားမယ်။ အဲဒါက မူလ Plan နဲ့ ကွဲသွားပြီ။",
              "Rebalancing ဆိုတာ ခွဲဝေမှုကို မူလအတိုင်း ပြန်ညှိတာပါ — တက်သွားတဲ့ Asset ကို နည်းနည်း ရောင်းပြီး၊ ကျသွားတဲ့ Asset ကို ဝယ်တယ်။ ဒါက အလိုလို \"ဈေးကြီးချိန် ရောင်း၊ ဈေးချိုချိန် ဝယ်\" ဖြစ်သွားတယ်။",
              "ဘယ်လောက်ကြာကြာ လုပ်ရမလဲ — 3 လ တစ်ခါ၊ ဒါမှမဟုတ် 6 လ တစ်ခါ စစ်ပါ။ နေ့တိုင်း လုပ်စရာ မလိုဘူး။"],
     "takeaway": "Rebalancing က \"ဈေးတက်တာကို ရောင်း၊ ဈေးကျတာကို ဝယ်\" ဆိုတဲ့ စည်းကမ်းကို အလိုလို လုပ်ပေးတယ်။",
     "apply": "DCA က အချိုးအတိုင်း ဝယ်သွားပေမယ့် ရှိပြီးသား ခွဲဝေမှုကို အလိုလို ပြန်မညှိပေးပါ — ခွဲဝေမှု လွဲသွားရင် Rebalancing သီးသန့် လုပ်ရပါမယ်။"},
    {"cat": "💰 Investing", "title": "Goal-Based Investing — ရည်ရွယ်ချက်နဲ့ Invest လုပ်ခြင်း",
     "body": ["Invest လုပ်တဲ့အခါ \"ဘာအတွက်\" ဆိုတာ သိရမယ် — ကလေးရဲ့ ပညာရေး၊ အိမ်ဝယ်ဖို့၊ အငြိမ်းစားအတွက်လား။ ရည်ရွယ်ချက် မတူရင် Plan မတူဘူး။",
              "ရည်ရွယ်ချက်တစ်ခုချင်းစီကို ခွဲထားပါ — ကလေးအတွက် သီးသန့်၊ Trading အတွက် သီးသန့်။ ရောထားရင် တစ်ခုခုလိုတဲ့အခါ နှစ်ခုလုံး ပျက်တယ်။",
              "ရည်ရွယ်ချက်နဲ့ အချိန်ကာလက Risk ကို ဆုံးဖြတ်တယ်။ 10 နှစ်အထက် ရည်ရွယ်ချက်ဆိုရင် Risk များတဲ့ Asset ထားနိုင်တယ်။ 1–2 နှစ်အတွင်း သုံးမယ့်ငွေဆိုရင် Risk နည်းတဲ့ နေရာမှာ ထားပါ။"],
     "takeaway": "ရည်ရွယ်ချက် မရှိတဲ့ Investment က လမ်းမရှိတဲ့ ခရီးပါ — ဘယ်ရောက်မယ် မသိဘူး။",
     "apply": "ဥပမာ — ကလေးရဲ့ ပညာရေး ရန်ပုံငွေလို နာမည်ပါ ပါတဲ့ Plan က Goal-based Investing ရဲ့ ဥပမာအကောင်းဆုံးပဲ။"},
]

# English translations of EDU_ARTICLES (Tab 4, Wai asked 2026-12-02) —
# same order, same categories, shown when Language = English.
# English translations of the 30 EDU_ARTICLES (Trading Psychology + Investing).
# Same order, same keys, same examples and numbers as the Burmese source.
# "cat" values are copied unchanged from the source.
EDU_ARTICLES_EN = [
    {"cat": "🧠 Trading Psychology", "title": "Accepting Losses as Part of the Plan",
     "body": ["Even a good setup does not win every time. In a system with a 50% win rate, losing on a single trade is normal. One losing trade does not mean you made a mistake — it is part of probability.",
              "The problem is not the loss itself, it is not accepting the loss. If you cannot accept a loss, you will move your stop-loss, add to the position, and a small loss turns into a big one.",
              "Do not judge a plan on a single trade. Follow the plan for about 20 trades first, then review it. That is when the win rate and R:R will tell you the truth."],
     "takeaway": "One losing trade is not a mistake — with a good plan, a loss is a cost.",
     "apply": "The rule is 1% risk — for example, on a $1,000 account a losing trade costs only $10. That is a cost you can afford."},
    {"cat": "🧠 Trading Psychology", "title": "Revenge Trading — Chasing Back a Loss",
     "body": ["Right after a loss, the first thought that appears is \"I have to win it back.\" Trades entered with that mindset have no plan and no analysis — they are entered out of anger.",
              "Studies show revenge trades lose more often than normal trades. That is because you are not trying to beat the market — you are trying to soothe your own feelings.",
              "The fix is simple — after a loss, take a 15-minute break. Close the chart. Then write in your diary what went wrong. If you reach 2 losses in a day, stop for the day."],
     "takeaway": "A trade entered right after a loss is not a trade — it is revenge.",
     "apply": "Your rule — stop when you reach 2 losses in a day. The day you break this rule is usually your biggest losing day."},
    {"cat": "🧠 Trading Psychology", "title": "FOMO — The Fear of Missing Out",
     "body": ["Seeing the price rise and thinking \"I will regret it if I don't enter\" is FOMO. Trades entered with this feeling usually buy at the very top, and then sell when the price falls back.",
              "The truth is — setups appear in the market every day. The trade you missed today is not the last trade. Tomorrow there will be new setups.",
              "The way to beat FOMO is a checklist. If the setup does not match the checklist, do not enter — no matter how much the price is rising. This one rule alone stops most losses."],
     "takeaway": "A missed trade is not a loss — a trade you entered and lost is the real loss.",
     "apply": "Tab 3 Daily Setup only shows a setup when the checklist is complete — if the score is not enough, not entering is the best decision."},
    {"cat": "🧠 Trading Psychology", "title": "Overtrading — Too Many Trades",
     "body": ["Many people think more trades mean more profit. In reality it is the opposite — more trades mean more fees, more mental tiredness, and more mistakes.",
              "Most professional traders take only 1–2 trades a day. They spend the rest of the time waiting, studying, and reviewing.",
              "The signs of overtrading are — entering without a plan, entering when the setup is not complete, entering out of boredom. If any of these is happening, it is better to close the chart and rest."],
     "takeaway": "Quality matters more than quantity — one good setup is better than ten bad ones.",
     "apply": "Your rule — at most 1 trade a day. This rule stops overtrading automatically."},
    {"cat": "🧠 Trading Psychology", "title": "Patience — You Only Win If You Can Wait",
     "body": ["The hardest job in trading is not buying or selling — it is waiting. Holding your hands back while no setup has appeared, waiting until the price reaches your zone.",
              "An impatient trader chases the price — buys when it rises, sells when it falls. A patient trader waits for the price to come to them.",
              "What should you do while waiting? Close the chart, re-read your diary, write tomorrow's plan in advance. Treat waiting itself as a job."],
     "takeaway": "Money in the market is not made by trading — it is made by being able to wait for the right moment.",
     "apply": "On a day when Tab 3 shows no setup, it says \"do not enter\" — being able to follow that is patience itself."},
    {"cat": "🧠 Trading Psychology", "title": "Discipline — Write the Plan Before You Trade",
     "body": ["A trade without a plan is no different from gambling. If you enter without writing down where you will enter, where the stop-loss goes, and where you will take profit, your emotions will make the decisions.",
              "A good plan does not even need a full page — about 5 lines are enough. Entry, SL, TP, risk %, and why you are taking this trade — that is all.",
              "Write the plan before you enter, not after. A plan written after entry tends to become a defence of the decision you already made."],
     "takeaway": "Plan the trade, then trade the plan — if you cannot follow the plan, it is because you do not trust it.",
     "apply": "Before you trade, fill in the 7-item checklist in Tab 4 — enter only when your Discipline Score is 100%."},
    {"cat": "🧠 Trading Psychology", "title": "Process vs Outcome — Look at the Process, Not the Result",
     "body": ["A trade that followed the plan and lost is not a \"wrong trade\". A trade that won by luck is not a \"right trade\". The result of a single trade is about luck.",
              "Professionals do not judge one trade at a time — they judge 20–30 trades together. If the process is right, the results will follow.",
              "The question to ask yourself is not \"Did I win?\" — it is \"Did I follow the plan?\" If you can answer that question honestly, you are already improving."],
     "takeaway": "You cannot control the outcome — you can only control the process.",
     "apply": "In your diary, write for every trade whether you \"followed the plan\"."},
    {"cat": "🧠 Trading Psychology", "title": "Confirmation Bias — Only Looking for What Agrees With You",
     "body": ["When you want to go long, you only see bullish news and do not want to see bearish news. That is confirmation bias — the brain's habit of searching only for what supports your own view.",
              "The danger is that you no longer see when your analysis is wrong. Even when a bearish sign appears on the chart, you comfort yourself by saying \"it is only temporary\".",
              "The fix is — before entering a trade, make yourself write down \"3 reasons this trade could be wrong\". If you cannot write even one, that is bias at work."],
     "takeaway": "Look for evidence that goes against your own view — that is what makes your analysis stronger.",
     "apply": "Check Tab 3's 7-item PA checklist exactly — if the checklist result and your own view disagree, trust the checklist."},
    {"cat": "🧠 Trading Psychology", "title": "Anchoring — Clinging to Your Buy Price",
     "body": ["\"I bought at $60,000, I will only sell when it gets back to $60,000\" — this thinking is anchoring. The market does not know the price you bought at, and it does not care.",
              "If you cling to your buy price, you hold a losing position for too long. While waiting for it to \"come back up\", the loss grows bigger.",
              "Judge the market only by the current price. Ask yourself: \"Would I buy at this price now?\" If the answer is no, there is no reason to keep holding."],
     "takeaway": "The market does not remember your entry — and neither should you.",
     "apply": "If a limit order has not been filled, just remember it has not been filled — the price has no duty to \"come back\" to your order price."},
    {"cat": "🧠 Trading Psychology", "title": "Greed — Take the Profit When the TP Is Hit",
     "body": ["When the target is reached and you are in profit, waiting instead of taking it because \"it will go higher\" is greed. If the price falls back, the profit disappears, and you are left regretting that you did not take it early.",
              "If your plan has a TP written in it, take it as soon as the TP is hit. If the price keeps rising after that, it does not matter — you already took your profit according to the plan.",
              "One method is partial profit — take half at TP1 and keep the other half running. You get a profit, and if it keeps rising you are still in."],
     "takeaway": "Taking a profit is never wrong — what is wrong is losing a profit to greed.",
     "apply": "In a lot size calculator, entering a TP shows the R:R — write a TP that reaches 1:2 and take it when it is hit."},
    {"cat": "🧠 Trading Psychology", "title": "Fear — Not Entering Because of the SL, or Exiting Too Early",
     "body": ["Fear comes in two forms — fear of losing (not daring to enter) and fear of losing the profit (exiting too early). Both break the plan.",
              "The root of fear is risk that is too big. If the risk is only 1% of your account, you can bear a loss — there is nothing to fear. But at 10% risk, anyone would be afraid.",
              "As soon as you reduce the position size, the fear fades by itself. If you feel afraid, remember it means the size is too big."],
     "takeaway": "The medicine for fear is a small position size.",
     "apply": "1% risk is small — for example, on a $1,000 account it is only $10. With risk this small, there is nothing to fear."},
    {"cat": "🧠 Trading Psychology", "title": "Writing a Diary — Your Best Teacher Is Your Record",
     "body": ["If you write down why you entered every trade and how you exited, after one month a pattern appears — like \"my trades entered out of FOMO lose the most\".",
              "Without a record, you repeat the same mistakes again and again without knowing you are making them. With a record, the mistakes appear right in front of your eyes.",
              "Writing it is simple — entry, SL, TP, why you entered, what the result was, what lesson you learned. Just 5 lines. One trade takes only 2 minutes."],
     "takeaway": "A trader without a record repeats mistakes — a trader with a record fixes them.",
     "apply": "Write every trade in your trading diary — on Sunday, read it back and look for the mistake that keeps repeating."},
    {"cat": "🧠 Trading Psychology", "title": "Taking a Break — Do Not Trade When You Are Tired",
     "body": ["Decisions need energy. Trading trade after trade, watching the chart for hours, and taking loss after loss tire the brain. When you are tired, your decisions start going wrong.",
              "Even professional traders stop after 2 losses. They do not trade when they have not slept. They do not open the chart when their mind is troubled.",
              "Taking a break is not wasting time — it is protecting your capital. The market will still be there tomorrow."],
     "takeaway": "A tired trader makes wrong decisions — resting is a strategy in itself.",
     "apply": "Stop when you reach 2 losses — that rule is the rule that protects your capital."},
    {"cat": "🧠 Trading Psychology", "title": "Small Wins — Consistency Over Home Runs",
     "body": ["New traders chase one trade with a huge profit. But traders who win in the long run take small profits again and again.",
              "With R:R 1:2 and a 40% win rate, out of 10 trades you win 4 and lose 6 — yet the total is still a profit. That is how the maths works.",
              "Do not try to hit a home run on every trade. Winning small and steady according to the plan is worth more in the long run."],
     "takeaway": "Trading is not a sprint — it is a marathon. Winning steadily is winning.",
     "apply": "If you are rebuilding from a small account — with 1% risk per trade and steady wins, the account grows little by little."},
    {"cat": "🧠 Trading Psychology", "title": "Do Not Blame the Market — Take Responsibility",
     "body": ["\"The market hunted my SL\" — this thinking shifts the blame to the market. The market does not hunt anyone, and it does not know where your SL is.",
              "Taking responsibility hurts, but it makes you stronger. If you say \"my plan was wrong\", you can fix the plan. If you say \"the market was wrong\", there is nothing you can fix.",
              "After every loss, ask — \"What did I do wrong?\" Write the answer in your diary. Only a trader who asks this question regularly improves."],
     "takeaway": "A trader who blames the market never improves — only a trader who fixes themselves improves.",
     "apply": "For every losing trade, write one line in your diary: \"what went wrong\"."},
    {"cat": "💰 Investing", "title": "Compounding — Interest on Interest",
     "body": ["Compounding means profit earning more profit. Suppose you earn 10% a year — in the first year $100 becomes $110, and in the second year 10% of $110 is $11. The longer the time, the faster it grows.",
              "The main fuel of compounding is time. If you put in $100 and add $10 a month for about 20 years, the result is amazing. The earlier you start, the better.",
              "That is why saving about $1 a day regularly matters — the amount is small, but there is a very long time ahead."],
     "takeaway": "In compounding, what matters most is not how much you put in — it is how early you start and how long you keep going.",
     "apply": "For example — if you DCA $1 a day, split across different coins, it compounds with time."},
    {"cat": "💰 Investing", "title": "DCA — Buying at the Average Price",
     "body": ["DCA (Dollar-Cost Averaging) means buying a fixed amount of money at regular times. When the price is low you get more, when the price is high you get less — the average price evens itself out.",
              "The biggest benefit of DCA is psychological — you no longer have to decide every day \"should I buy now or wait?\" It just buys automatically according to the plan.",
              "DCA is not about catching the lowest price — it is about protecting yourself from buying at the highest price. For a long-term investor, it is one of the simplest and most effective methods."],
     "takeaway": "DCA is not about predicting the price — it is about not needing to predict it.",
     "apply": "If you DCA $1 every day, it buys automatically whether the price rises or falls — that is the best example of DCA."},
    {"cat": "💰 Investing", "title": "Diversification — Do Not Put Everything in One Place",
     "body": ["\"Don't put all your eggs in one basket\" — that is the basis of diversification. If a single asset falls, you lose everything.",
              "Diversification means splitting across different assets — crypto, stocks, gold, cash and so on. If one falls, another holds it up.",
              "But splitting too much is also not good — you no longer know what you are holding. About 4–6 kinds is enough."],
     "takeaway": "Diversification does not increase your profit — but it controls your loss.",
     "apply": "DCA-ing split across different coins — for example, BTC 50% / ETH 30% / SOL 20%. That is diversification."},
    {"cat": "💰 Investing", "title": "Risk vs Return — The More Profit You Want, the More Risk There Is",
     "body": ["Every investment with high returns carries high risk. \"No risk, high return\" is a lie — be careful of anyone who says that.",
              "What matters is understanding the risk first. Crypto can fall 50% in a year, and it can also rise. Only invest in crypto if you can accept that.",
              "There are ways to reduce risk — holding for a long time, splitting it up (diversification), and only putting in money you can afford to lose."],
     "takeaway": "Before you ask about the return, ask about the risk first — \"what is the worst that could happen?\"",
     "apply": "The 1% risk rule in a trading account is a way of controlling risk — invest with the same mindset."},
    {"cat": "💰 Investing", "title": "Time in the Market — Do Not Try to Predict the Price",
     "body": ["Many people wait, saying \"I will buy when the price falls.\" The problem is that nobody knows the lowest price. While waiting, if the price rises, it becomes even harder to enter.",
              "Studies show that if you miss the market's best 10 days, your long-term return can fall by more than half. The best days are usually right next to the worst days.",
              "Time in the market matters more than timing the market — staying in the market for a long time and buying regularly is better than predicting."],
     "takeaway": "Do not try to time the market — spend a long time in the market.",
     "apply": "Buying DCA every day is an example of time in the market — you do not predict the price."},
    {"cat": "💰 Investing", "title": "Emergency Fund First — Before You Invest",
     "body": ["Before you invest, the first thing to do is build an emergency fund — keep 3–6 months of living expenses somewhere you can reach easily.",
              "If you invest without an emergency fund, when you suddenly need money you will have to sell your investment while the price is down. That often becomes the biggest loss.",
              "An emergency fund does not pay a profit, but it lets you sleep. It is the foundation that lets you invest with a calm mind."],
     "takeaway": "An emergency fund is not an investment — but it is what protects your investment.",
     "apply": "DCA-ing about $1 a day is an amount that does not touch the emergency fund — splitting it like this is right."},
    {"cat": "💰 Investing", "title": "Inflation — Money Loses Value Just by Sitting There",
     "body": ["If you keep money at home, the amount does not go down, but its value does. When prices rise, what you could buy for $100 before now costs $110. That is inflation.",
              "If inflation is 3% a year, after 10 years the value of the money has fallen by about 25%. If the bank only pays 1% interest, you are actually losing.",
              "That is why investing is not about \"wanting more money\" — it is about \"not letting the value of money fall\". The first purpose is protection."],
     "takeaway": "Keeping money unused is also a kind of risk — inflation risk.",
     "apply": "Rather than keeping it in Myanmar kyat, DCA-ing into assets like BTC/ETH has a better chance of holding value in the long run."},
    {"cat": "💰 Investing", "title": "Long-Term Mindset — Look 5–10 Years Ahead",
     "body": ["One day or one week of price movement is noise. Looking 5–10 years ahead, the market has a rising direction — with ups and downs along the way.",
              "For a long-term investor, a falling price is not something to fear — it looks like a chance to buy. That becomes even more powerful when combined with DCA.",
              "The way to keep a long-term mind is not to look at the chart every day. If you are DCA-ing, checking once a week or once a month is enough."],
     "takeaway": "You only win in the long run if you can ignore the market's noise.",
     "apply": "Sticking to a DCA plan for about 1 year — that is the start of a long-term mindset."},
    {"cat": "💰 Investing", "title": "ETF / Index Fund Basics — What Is the S&P 500?",
     "body": ["The S&P 500 is the combined price of 500 large companies in the US. Buying an S&P 500 index fund is like owning all 500 companies at once.",
              "The advantage of an index fund is that it is cheap and gives you diversification automatically. You do not need to pay a fund manager to pick stocks — it just follows the index.",
              "In history, the S&P 500 has returned about 10% a year on average (with ups and downs). Buying an index is less risky than picking a single stock."],
     "takeaway": "If picking a single stock is hard, buy the index — you are buying the whole market.",
     "apply": "SPCX is not the S&P 500 — it is a SpaceX perpetual. The S&P 500 index itself is shown separately in Tab 2."},
    {"cat": "💰 Investing", "title": "Dividend — What Is a Profit Share?",
     "body": ["A dividend is money a company pays its shareholders from its profit. Just by holding the stock, you can get about 2–4% a year.",
              "If you reinvest the dividend, compounding happens — the dividend buys new shares, and the new shares pay more dividends.",
              "Dividend stocks tend to hold up when prices fall — because investors hesitate to sell them because of the dividend."],
     "takeaway": "A dividend is not profit only when the price rises — you earn income just by holding.",
     "apply": "If a long-term portfolio includes assets that pay dividends, you keep earning income even when prices fall."},
    {"cat": "💰 Investing", "title": "Asset Allocation — Splitting by Age and Risk",
     "body": ["Asset allocation is how you split your money — stocks, bonds, gold, cash and so on. The split decides your portfolio's gains and losses.",
              "When you are young, you can hold more risky assets (stocks, crypto) — you have a long time, so even if the price falls you can wait for it to come back. When you are older, you should hold more stable things like bonds and cash.",
              "A simple rule is \"100 − your age = stock %\". At age 30, that is 70% stocks and 30% bonds/cash — this is only a guide, not exact."],
     "takeaway": "How you split it matters more than what you buy.",
     "apply": "A young person has a long time, so they can follow a higher-risk plan — an older person should follow a lower-risk plan."},
    {"cat": "💰 Investing", "title": "Panic Selling — Selling When the Price Falls",
     "body": ["When the price falls, everyone is afraid. Thinking \"it will fall even more\", they sell. Then when the price rises back, they regret \"I sold too early\".",
              "History shows that after every market crash, prices rise back. After the 2008 and 2020 crashes, prices reached new highs. Those who sold made their loss permanent.",
              "To beat panic, you need a plan in advance — write down beforehand what you will do if the price falls. If you are DCA-ing, see a falling price as a chance to buy."],
     "takeaway": "Selling when the price falls makes the loss permanent — with a plan, there is no panic.",
     "apply": "For example, in a month when BTC fell 24%, someone doing DCA bought at a cheaper price."},
    {"cat": "💰 Investing", "title": "Cost of Waiting — The Price of Waiting",
     "body": ["Someone who waits, saying \"I will buy when the price falls\", spends time waiting for the price to fall. In that time, if the price rises, buying becomes more expensive.",
              "There is no perfect entry. Trying to catch the lowest price usually ends with never entering the market at all.",
              "If you have decided to enter, enter half now and add the other half if the price falls — that reduces the cost of waiting."],
     "takeaway": "Waiting without entering is also a decision — and that decision is often expensive.",
     "apply": "DCA solves the cost of waiting — because you buy every day, you do not need to wait for the price."},
    {"cat": "💰 Investing", "title": "Rebalancing — Bringing the Split Back in Line",
     "body": ["If you set your portfolio as BTC 50% / ETH 30% / SOL 20%, over time BTC rises and becomes 60%. That has drifted away from the original plan.",
              "Rebalancing means bringing the split back to the original — sell a little of the asset that rose and buy the one that fell. That automatically becomes \"sell when expensive, buy when cheap\".",
              "How often should you do it? Check once every 3 months or 6 months. There is no need to do it every day."],
     "takeaway": "Rebalancing automatically carries out the rule \"sell what rose, buy what fell\".",
     "apply": "DCA buys in set proportions, but it does not automatically restore your existing allocation — if the split drifts, you still need to rebalance."},
    {"cat": "💰 Investing", "title": "Goal-Based Investing — Investing With a Purpose",
     "body": ["When you invest, you need to know \"what for\" — a child's education, buying a house, retirement? If the purpose is different, the plan is different.",
              "Keep each purpose separate — one for a child, one for trading. If you mix them, when one is needed, both are ruined.",
              "The purpose and the time horizon decide the risk. For a purpose more than 10 years away, you can hold riskier assets. For money you will use within 1–2 years, keep it in a low-risk place."],
     "takeaway": "Investing without a purpose is a journey without a road — you do not know where you will end up.",
     "apply": "For example — a plan with a name in it, like a fund for a child's education, is the best example of goal-based investing."},
]

# ==========================================
# TAB 4: Trading Psychology (daily tip + pre-trade checklist)
# ==========================================
with tabs[3]:
    st.header(t("🧠 Trading Psychology", "🧠 Trading Psychology"))

    daily_tips = [
        ("Trade တစ်ပွဲမှာ Risk 1-2% ပဲ ယူပါ။ တစ်ပွဲတည်း များများရှုံးရင် ပြန်ကောက်ဖို့ အရမ်းခက်သွားမယ်။",
         "Risk only 1-2% per trade. One big loss is very hard to recover from."),
        ("Plan ရေးပြီးမှ Trade လုပ်ပါ — Plan မရှိတဲ့ Trade က လောင်းကစားပဲ။",
         "Plan the trade, then trade the plan. A trade without a plan is gambling."),
        ("ရှုံးတဲ့ Trade က သင်ခန်းစာပါ — Plan အတိုင်း လုပ်ပြီး ရှုံးရင် မင်းမှားတာ မဟုတ်ဘူး၊ ဈေးကွက်က အဲဒီလိုပဲ။",
         "A losing trade is a lesson. If you followed your plan and lost, you did nothing wrong — that is the market."),
        ("Revenge Trade ကို လုံးဝ မလုပ်ပါနဲ့ — ရှုံးပြီးပြီးချင်း ပြန်ဝင်ရင် နှစ်ဆ ရှုံးတတ်တယ်။",
         "Never revenge trade. Entering right after a loss usually doubles it."),
        ("FOMO က အဈေးအကြီးဆုံး စိတ်ခံစားမှုပါ — ဈေးတက်နေတာမြင်ပြီး လိုက်ဝင်တာ များသောအားဖြင့် နောက်ကျသွားပြီ။",
         "FOMO is the most expensive emotion. Chasing a pump usually means you are already late."),
        ("Stop-loss က မင်းရဲ့ Seat Belt ပါ — မပါဘဲ ကားမောင်းသလို အန္တရာယ်များတယ်။",
         "Your stop-loss is your seatbelt. Trading without one is like driving without it."),
        ("Target ရောက်ရင် Profit ယူပါ — လောဘကြီးပြီး ထပ်စောင့်တာ များသောအားဖြင့် အမြတ်ပျောက်သွားတတ်တယ်။",
         "Take profit at your target. Waiting for more out of greed often turns a win into a loss."),
        ("တစ်နေ့ Setup ကောင်းကောင်း တစ်ပွဲက Setup မကောင်းတဲ့ ဆယ်ပွဲထက် ပိုကောင်းတယ်။",
         "One good setup a day beats ten forced trades."),
        ("Diary ရေးပါ — မင်းရဲ့ မှတ်တမ်းက မင်းရဲ့ အကောင်းဆုံး ဆရာပဲ။",
         "Keep a journal. Your diary is your best teacher."),
        ("ဈေးကွက်က မနက်ဖြန်လည်း ရှိနေမယ် — မင်းရဲ့ Capital က ရှိနေဖို့ လိုတယ်။",
         "The market will be here tomorrow. Your capital needs to be here too."),
        ("Chart ကို Trade လုပ်ပါ၊ သတင်းအတင်းကို မလုပ်ပါနဲ့ — သတင်းက ဈေးကို လိုက်တာပါ၊ ဈေးက သတင်းကို မလိုက်ဘူး။",
         "Trade the chart, not the hype. Price moves first; the news follows."),
        ("မသေချာရင် မဝင်ပါနဲ့ — မဝင်တာလည်း Position တစ်မျိုးပဲ။",
         "If you are unsure, stay out. No trade is also a position."),
        ("အပတ်တိုင်း တနင်္ဂနွေမှာ Diary ပြန်ဖတ်ပါ — ထပ်တလဲလဲ မှားနေတဲ့ အမှားကို ရှာပြီး ပြင်ပါ။",
         "Review your diary every Sunday. Find the mistake you keep repeating, and fix it."),
        ("စိတ်ငြိမ်မှ Trade လုပ်ပါ — စိတ်ရှုပ်နေချိန်၊ အိပ်ရေးပျက်ချိန်မှာ ဆုံးဖြတ်ချက်တွေ မှားတတ်တယ်။",
         "Trade only with a calm mind. Tired or emotional decisions are usually wrong ones."),
    ]
    tip_idx = datetime.now(YGN).timetuple().tm_yday % len(daily_tips)
    tip_mm, tip_en = daily_tips[tip_idx]
    st.subheader(t("📖 ဒီနေ့ရဲ့ ပညာပေး Tip", "📖 Today's Tip"))
    st.success(t(tip_mm, tip_en))

    st.write(t("Trade မလုပ်ခင် ဒီ Checklist ကို အကုန်ဖြည့်ပြီးမှ ဝင်ပါ — တစ်ခုခု ကျန်နေရင် မဝင်တာက ပိုကောင်းပါတယ်။",
               "Complete this checklist before every trade — if anything is unchecked, it is better not to enter."))

    psych_items = [
        t("Stop-loss ထားပြီးပြီ။", "Stop-loss is set."),
        t("Risk:Reward အနည်းဆုံး 1:2 ရှိတယ်။", "Risk:Reward is at least 1:2."),
        t("Position Size တွက်ပြီးပြီ (Risk ≤ 2%)။", "Position size calculated (risk ≤ 2%)."),
        t("Trade Plan ကို ရေးပြီးပြီ။", "Trading plan is written down."),
        t("Revenge Trade မဟုတ်ဘူး။", "This is not a revenge trade."),
        t("FOMO ကြောင့် ဝင်တာ မဟုတ်ဘူး။", "Not entering out of FOMO."),
        t("စိတ်အေးအေးနဲ့ ဆုံးဖြတ်ထားတာ။", "Decided with a calm, clear mind."),
    ]
    checked = 0
    for i, item in enumerate(psych_items):
        if st.checkbox(item, key=f"psych_{i}"):
            checked += 1
    score = checked / len(psych_items) * 100
    st.progress(int(score))
    st.write(t(f"Discipline Score: {score:.0f}% ({checked}/{len(psych_items)})",
               f"Discipline Score: {score:.0f}% ({checked}/{len(psych_items)})"))
    if score == 100:
        st.success(t("✅ အားလုံး ပြည့်စုံပါပြီ — Plan အတိုင်း Trade လုပ်နိုင်ပါတယ်။", "✅ All checks passed — you may trade according to your plan."))
    elif score >= 70:
        st.warning(t("⚠️ နည်းနည်း ကျန်နေသေးတယ် — ကျန်တာကို စစ်ပြီးမှ ဝင်ပါ။", "⚠️ Almost there — finish the remaining checks before entering."))
    else:
        st.error(t("🛑 Checklist မပြည့်သေးပါ — အခု Trade မလုပ်တာ ပိုကောင်းပါတယ်။", "🛑 Checklist incomplete — better not to trade right now."))

    st.markdown("---")
    st.subheader(t("📚 နေ့စဉ် ပညာပေး ဆောင်းပါး — Trading + Investing", "📚 Daily Education — Trading + Investing"))
    st.write(t("Trading Psychology နဲ့ Investing အကြောင်း ဆောင်းပါးအတို တစ်နေ့ တစ်ပုဒ် — ဖတ်ပြီး ကိုယ့် Trading / Invest Plan နဲ့ တိုက်ဆိုင်စဉ်းစားပါ။",
               "One short article a day on trading psychology and investing — read it and compare it with your own trading / investing plan."))
    ARTICLES = EDU_ARTICLES if _is_mm else EDU_ARTICLES_EN
    # v5.9.1: language-specific selectbox key. A shared "edu_sel" key kept stale
    # widget state across language switches (Burmese options showing in English
    # mode + TypeError on edu_idx), so each language gets its own widget.
    _edu_sel_key = "edu_sel_mm" if _is_mm else "edu_sel_en"
    if "edu_idx" not in st.session_state:
        st.session_state["edu_idx"] = datetime.now(YGN).timetuple().tm_yday % len(ARTICLES)
    if _edu_sel_key not in st.session_state:
        st.session_state[_edu_sel_key] = st.session_state["edu_idx"]
    nav1, nav2, nav3 = st.columns(3)
    if nav1.button(t("⬅️ အရင်တစ်ပုဒ်", "⬅️ Previous"), key="edu_prev"):
        st.session_state["edu_idx"] = (st.session_state["edu_idx"] - 1) % len(ARTICLES)
        st.session_state[_edu_sel_key] = st.session_state["edu_idx"]
        st.rerun()
    if nav2.button(t("📅 ဒီနေ့ ဆောင်းပါး", "📅 Today's article"), key="edu_today"):
        st.session_state["edu_idx"] = datetime.now(YGN).timetuple().tm_yday % len(ARTICLES)
        st.session_state[_edu_sel_key] = st.session_state["edu_idx"]
        st.rerun()
    if nav3.button(t("နောက်တစ်ပုဒ် ➡️", "Next ➡️"), key="edu_next"):
        st.session_state["edu_idx"] = (st.session_state["edu_idx"] + 1) % len(ARTICLES)
        st.session_state[_edu_sel_key] = st.session_state["edu_idx"]
        st.rerun()

    def _edu_pick():
        st.session_state["edu_idx"] = st.session_state[_edu_sel_key]

    st.selectbox(t("ဆောင်းပါး ရွေးပါ", "Choose an article"),
                 options=list(range(len(ARTICLES))),
                 format_func=lambda i: f"{ARTICLES[i]['cat']} — {ARTICLES[i]['title']}",
                 key=_edu_sel_key, on_change=_edu_pick)
    try:
        _ei = int(st.session_state["edu_idx"]) % len(ARTICLES)
    except (KeyError, TypeError, ValueError):
        _ei = datetime.now(YGN).timetuple().tm_yday % len(ARTICLES)
    st.session_state["edu_idx"] = _ei
    art = ARTICLES[_ei]
    st.subheader(f"📖 {art['title']}")
    st.caption(t(f"{art['cat']} · {len(ARTICLES)} ပုဒ်ထဲက {st.session_state['edu_idx'] + 1} ပုဒ်မြောက်", f"{art['cat']} · Article {st.session_state['edu_idx'] + 1} of {len(ARTICLES)}"))
    for _p in art["body"]:
        st.write(_p)
    st.success(f"💡 {t('အဓိက မှတ်ချက်', 'Key takeaway')}: {art['takeaway']}")
    st.info(f"👉 {t('ကိုယ့်အတွက်', 'For you')}: {art['apply']}")

if SHOW_EXTRA_TABS:  # hidden tab — set SHOW_EXTRA_TABS=True near top to re-enable
    # ==========================================
    # TAB 5: Trading Diary (RR, Volume, chart screenshot — saved to CSV)
    # ==========================================
    with tabs[4]:
        st.header(t("📓 Trading Diary", "📓 Trading Diary"))

        diary_cols = ["Pair", "Type", "Entry", "Exit", "Return %", "RR Ratio",
                      "Volume", "Result", "Setup", "Notes", "Chart"]

        # Load saved diary once per session
        if "journal_data" not in st.session_state:
            if os.path.exists(DIARY_FILE):
                try:
                    df_old = pd.read_csv(DIARY_FILE)
                    for c in diary_cols:
                        if c not in df_old.columns:
                            df_old[c] = ""
                    st.session_state.journal_data = df_old[diary_cols].to_dict("records")
                except Exception:
                    st.session_state.journal_data = []
            else:
                st.session_state.journal_data = []

        def save_diary():
            pd.DataFrame(st.session_state.journal_data).to_csv(DIARY_FILE, index=False)

        with st.form("diary_form", clear_on_submit=True):
            col_a, col_b, col_c = st.columns(3)
            with col_a:
                j_symbol = st.selectbox(t("အရောင်းအဝယ် Pair", "Trading Pair"), list(tv_symbols.keys()))
                j_type = st.radio(t("Position အမျိုးအစား", "Position Type"), ["Buy (Long)", "Sell (Short)"])
            with col_b:
                j_entry = st.number_input(t("Entry ဈေး", "Entry Price"), min_value=0.0, format="%.4f")
                j_exit = st.number_input(t("Exit ဈေး", "Exit Price"), min_value=0.0, format="%.4f")
                j_rr = st.number_input(t("RR Ratio (1 : X)", "RR Ratio (1 : X)"), min_value=0.0, value=2.0, step=0.5, format="%.1f")
            with col_c:
                j_volume = st.number_input(t("Volume (USDT)", "Volume (USDT)"), min_value=0.0, format="%.2f")
                j_result = st.selectbox(t("ရလဒ်", "Result"), ["Win 🏆", "Loss 💔", "Break Even 🤝"])
                j_setup = st.selectbox(t("Setup အမျိုးအစား", "Setup Type"), ["Price Action", "SMC"])

            j_notes = st.text_input(t("မှတ်ချက်", "Notes"))
            j_chart = st.file_uploader(t("📸 Chart Screenshot ပုံ (Chart Screenshot ရိုက်ထားတဲ့ပုံကို တင်ပါ)",
                                         "📸 Chart Screenshot (upload a screenshot of your chart)"),
                                       type=["png", "jpg", "jpeg"])

            submitted = st.form_submit_button(t("💾 မှတ်တမ်းတင်ရန်", "💾 Save to Diary"))
            if submitted:
                if j_entry > 0 and j_exit > 0:
                    ret_pct = (j_exit - j_entry) / j_entry * 100
                    if j_type.startswith("Sell"):
                        ret_pct = -ret_pct
                else:
                    ret_pct = 0.0
                chart_name = ""
                if j_chart is not None:
                    os.makedirs(DIARY_IMG_DIR, exist_ok=True)
                    safe_name = "".join(c for c in j_chart.name if c.isalnum() or c in ("-", "_", "."))
                    chart_name = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + safe_name
                    with open(os.path.join(DIARY_IMG_DIR, chart_name), "wb") as f:
                        f.write(j_chart.getbuffer())
                st.session_state.journal_data.append({
                    "Pair": j_symbol, "Type": j_type, "Entry": j_entry,
                    "Exit": j_exit, "Return %": round(ret_pct, 2),
                    "RR Ratio": j_rr, "Volume": j_volume,
                    "Result": j_result, "Setup": j_setup, "Notes": j_notes,
                    "Chart": chart_name
                })
                save_diary()
                st.success(t("မှတ်တမ်းတင်ပြီးပါပြီ — CSV ဖိုင်ထဲလည်း သိမ်းထားပါတယ်။",
                             "Saved! Also stored in the CSV file."))

        if st.session_state.journal_data:
            df_j = pd.DataFrame(st.session_state.journal_data)
            s1, s2, s3, s4 = st.columns(4)
            total = len(df_j)
            wins = (df_j["Result"].astype(str).str.startswith("Win")).sum()
            win_rate = (wins / total * 100) if total else 0.0
            avg_ret = df_j["Return %"].mean() if "Return %" in df_j.columns else 0.0
            avg_rr = df_j["RR Ratio"].mean() if "RR Ratio" in df_j.columns else 0.0
            s1.metric(t("Total Trades", "Total Trades"), total)
            s2.metric(t("Win Rate", "Win Rate"), f"{win_rate:.1f}%")
            s3.metric(t("Avg Return / Trade", "Avg Return / Trade"), f"{avg_ret:.2f}%")
            s4.metric(t("Avg RR Ratio", "Avg RR Ratio"), f"1:{avg_rr:.1f}")
            st.dataframe(df_j, use_container_width=True)
            st.download_button(
                t("⬇️ Diary CSV Download လုပ်ရန်", "⬇️ Download Diary CSV"),
                data=pd.DataFrame(st.session_state.journal_data).to_csv(index=False).encode("utf-8"),
                file_name="trading_diary.csv", mime="text/csv")

            # Show saved chart screenshots (newest first)
            with_images = [r for r in reversed(st.session_state.journal_data)
                           if str(r.get("Chart", "")).strip() != ""
                           and os.path.exists(os.path.join(DIARY_IMG_DIR, str(r["Chart"])))]
            if with_images:
                st.subheader(t("📸 သိမ်းထားတဲ့ Chart ပုံများ", "📸 Saved Chart Screenshots"))
                for r in with_images[:6]:
                    st.caption(f"{r.get('Pair', '')} — {r.get('Type', '')} — {r.get('Result', '')} — {r.get('Notes', '')}")
                    st.image(os.path.join(DIARY_IMG_DIR, str(r["Chart"])), use_container_width=True)

            if st.checkbox(t("မှတ်တမ်းအားလုံး ဖျက်ရန် (အတည်ပြုရန်)", "Delete all records (confirm)"), key="diary_clear_confirm"):
                if st.button(t("🗑️ အကုန်ဖျက်မယ်", "🗑️ Delete All"), key="diary_clear"):
                    st.session_state.journal_data = []
                    if os.path.exists(DIARY_FILE):
                        os.remove(DIARY_FILE)
                    st.rerun()
        else:
            st.info(t("မှတ်တမ်းမရှိသေးပါ — အပေါ်က Form မှာ Trade တစ်ခု ထည့်ပါ။",
                      "No records yet — add a trade in the form above."))
        st.caption(t("⚠️ Diary နဲ့ ပုံတွေကို App နဲ့အတူ ဖိုင်ထဲ သိမ်းထားပါတယ်။ App ကို ပြန်တင်ရင် (redeploy) ပျောက်နိုင်လို့ အခါအားလျော်စွာ Download လုပ်ပြီး သိမ်းထားပါ။",
                     "⚠️ The diary and images are stored in files next to the app. They can be lost on redeploy, so download a backup copy from time to time."))

if SHOW_EXTRA_TABS:  # hidden tab — set SHOW_EXTRA_TABS=True near top to re-enable
    # ==========================================
    # TAB 6: Lot Size Calculator (risk-based position sizing)
    # ==========================================
    with tabs[5]:
        st.header(t("🧮 Lot Size Calculator", "🧮 Lot Size Calculator"))
        st.write(t("Account Balance နဲ့ Risk % ပေါ်မူတည်ပြီး ဘယ်လောက် Lot (Quantity) ဝင်ရမလဲ တွက်ပေးပါတယ် — SL ထိရင် ဆုံးရှုံးမယ့်ငွေက Risk Amount အတိအကျပဲ ဖြစ်မယ်။",
                   "Calculates how much to buy/sell (quantity) from your account balance and risk % — if the stop-loss is hit, you lose exactly the risk amount."))

        in_col, out_col = st.columns([1, 1])
        with in_col:
            st.subheader(t("📝 ထည့်သွင်းရန်", "📝 Inputs"))
            if st.session_state.get("ls_pair") not in PA_PAIRS:
                st.session_state["ls_pair"] = PA_PAIRS[0]
            ls_pair = st.selectbox(t("Pair", "Pair"), PA_PAIRS, key="ls_pair")
            if st.button(t("📥 Live Price ယူမယ်", "📥 Get Live Price"), key="ls_live_btn"):
                lp, _lp_chg = get_live_price(ls_pair)
                if lp is not None:
                    st.session_state["ls_entry_input"] = float(lp)
                    st.success(t(f"Live Price: ${lp:,.2f} — Entry မှာ ထည့်ပြီးပြီ။",
                                 f"Live price: ${lp:,.2f} — filled into Entry."))
                    st.rerun()
                else:
                    st.warning(t("Live Price ဆွဲမရပါ — Entry ကို ကိုယ်တိုင် ရိုက်ပါ။",
                                 "Could not fetch live price — enter the price manually."))
            ls_balance = st.number_input(t("Account Balance (USDT)", "Account Balance (USDT)"),
                                         min_value=0.0, value=100.0, step=10.0, format="%.2f", key="ls_balance")
            ls_risk = st.number_input(t("Risk per Trade (%)", "Risk per Trade (%)"),
                                      min_value=0.1, max_value=10.0, value=1.0, step=0.5, format="%.1f", key="ls_risk")
            ls_dir = st.radio(t("Direction", "Direction"), ["Long (Buy)", "Short (Sell)"],
                              horizontal=True, key="ls_dir")
            ls_entry = st.number_input(t("Entry Price ($)", "Entry Price ($)"),
                                       min_value=0.0, value=0.0, format="%.4f", key="ls_entry_input")
            ls_sl = st.number_input(t("Stop Loss Price ($)", "Stop Loss Price ($)"),
                                    min_value=0.0, value=0.0, format="%.4f", key="ls_sl_input")
            ls_tp = st.number_input(t("Take Profit Price ($) — မရှိရင် 0 ထားပါ", "Take Profit Price ($) — 0 if none"),
                                    min_value=0.0, value=0.0, format="%.4f", key="ls_tp_input")
            ls_lev = st.number_input(t("Leverage (x)", "Leverage (x)"),
                                     min_value=1, max_value=125, value=10, step=1, key="ls_lev")

        with out_col:
            st.subheader(t("📊 ရလဒ်", "📊 Results"))
            is_long = ls_dir.startswith("Long")
            err = None
            if ls_entry <= 0 or ls_sl <= 0:
                st.info(t("Entry နဲ့ Stop Loss ဈေးတွေ ထည့်ပါ — ရလဒ် ချက်ချင်း တွက်ပြပါမယ်။",
                          "Enter Entry and Stop Loss prices — results calculate instantly."))
            elif ls_entry == ls_sl:
                err = t("Entry နဲ့ Stop Loss တူလို့ မရပါ။",
                        "Entry and Stop Loss cannot be the same.")
            elif is_long and ls_sl > ls_entry:
                err = t("Long အတွက် Stop Loss က Entry အောက်မှာ ရှိရမယ်။",
                        "For a Long, the Stop Loss must be below Entry.")
            elif (not is_long) and ls_sl < ls_entry:
                err = t("Short အတွက် Stop Loss က Entry အပေါ်မှာ ရှိရမယ်။",
                        "For a Short, the Stop Loss must be above Entry.")
            if err:
                st.error(err)
            elif ls_entry > 0 and ls_sl > 0:
                risk_amt = ls_balance * ls_risk / 100.0
                risk_per_unit = abs(ls_entry - ls_sl)
                qty = risk_amt / risk_per_unit
                pos_value = qty * ls_entry
                margin = pos_value / ls_lev
                margin_pct = (margin / ls_balance * 100.0) if ls_balance > 0 else 0.0
                if qty >= 1000:
                    qty_str = f"{qty:,.2f}"
                elif qty >= 1:
                    qty_str = f"{qty:,.4f}"
                else:
                    qty_str = f"{qty:,.6f}"
                m1, m2 = st.columns(2)
                m1.metric(t("Risk Amount (ဆုံးရှုံးနိုင်ငွေ)", "Risk Amount"), f"${risk_amt:,.2f}")
                m2.metric(t("Risk per Unit", "Risk per Unit"), f"${risk_per_unit:,.4f}")
                m1.metric(t("Position Size (Lot / Quantity)", "Position Size (Lot / Quantity)"), qty_str)
                m2.metric(t("Position Value", "Position Value"), f"${pos_value:,.2f}")
                m1.metric(t("Required Margin", "Required Margin"), f"${margin:,.2f}")
                m2.metric(t("Margin / Balance", "Margin / Balance"), f"{margin_pct:.1f}%")
                if ls_tp > 0:
                    rr = abs(ls_tp - ls_entry) / risk_per_unit
                    st.metric(t("Risk : Reward", "Risk : Reward"), f"1 : {rr:.2f}")
                    st.write(t(f"TP ထိရင် အမြတ် ≈ ${risk_amt * rr:,.2f} • SL ထိရင် အရှုံး = ${risk_amt:,.2f}",
                               f"If TP hits, profit ≈ ${risk_amt * rr:,.2f} • If SL hits, loss = ${risk_amt:,.2f}"))
                st.markdown("---")
                st.write(t(f"🧮 ဖော်မြူလာ: Quantity = (Balance ${ls_balance:,.0f} × {ls_risk:.1f}%) ÷ |Entry − SL| = ${risk_amt:,.2f} ÷ ${risk_per_unit:,.4f}",
                           f"🧮 Formula: Quantity = (Balance ${ls_balance:,.0f} × {ls_risk:.1f}%) ÷ |Entry − SL| = ${risk_amt:,.2f} ÷ ${risk_per_unit:,.4f}"))
                if margin > ls_balance:
                    st.warning(t(f"⚠️ Margin ${margin:,.2f} က Balance ${ls_balance:,.2f} ထက် များနေတယ် — Leverage မြှင့်တာ (သို့) Risk % လျှော့တာ လုပ်ပါ။",
                                 f"⚠️ Margin ${margin:,.2f} exceeds your balance ${ls_balance:,.2f} — raise leverage or lower risk %."))
                elif margin_pct > 50:
                    st.warning(t("⚠️ Margin က Balance ရဲ့ 50% ကျော်နေတယ် — Position ကြီးနေတယ်၊ သတိထားပါ။",
                                 "⚠️ Margin is over 50% of your balance — the position is large, be careful."))
                st.caption(t("💡 Quantity ကို Exchange ရဲ့ Step Size အတိုင်း အောက်ကို ချပြီး ရိုက်ပါ (ဥပမာ 0.0123 → 0.012)။ Fee (ကော်မရှင်) မပါဝင်သေးပါ။",
                             "💡 Round the quantity DOWN to the exchange's step size (e.g. 0.0123 → 0.012). Trading fees are not included."))
                if ls_pair in FX_PAIRS:
                    st.caption(t(f"💱 Forex အတွက် Quantity က Base Currency Unit ပါ — Standard Lot = Quantity ÷ 100,000 ≈ {qty / 100000:.3f} lot။ Position Value / Margin က ခန့်မှန်းချက်သာ (Quote Currency ပြောင်းနှုန်း မပါပါ) — Broker ရဲ့ Lot နဲ့ Margin ကို MT5 မှာ ပြန်စစ်ပါ။",
                                 f"💱 For Forex, quantity is in base-currency units — standard lots = quantity ÷ 100,000 ≈ {qty / 100000:.3f} lot. Position value / margin are approximations only (no quote-currency conversion) — re-check lot and margin in MT5."))

# Financial Literacy lessons (Tab 8) — 24 lessons, 8 per level.
# Each: level, title, body (3 short paragraphs), takeaway, apply.
FIN_LESSONS = [
    # ---------- BASIC (အခြေခံ) ----------
    {"level": "basic", "title": "ငွေဆိုတာ ဘာလဲ",
     "body": ["ငွေဆိုတာ ကုန်ပစ္စည်း လဲလှယ်ဖို့ သုံးတဲ့ ကိရိယာပါ — သူ့ဘာသာ တန်ဖိုး မရှိဘူး၊ လူတွေ လက်ခံလို့ တန်ဖိုးရှိတာပါ။ ငွေရဲ့ အလုပ်က သုံးခုပဲ — ဝယ်ဖို့၊ စုဖို့၊ တိုင်းတာဖို့။",
              "ငွေများတိုင်း ချမ်းသာတာ မဟုတ်ဘူး — ဝင်ငွေ များပြီး ထွက်ငွေလည်း များနေရင် လက်ထဲ ဘာမှ မကျန်ဘူး။ ချမ်းသာတယ်ဆိုတာ ဝင်ငွေနဲ့ ထွက်ငွေကြားက ကွာခြားချက် (စုနိုင်တဲ့ ပမာဏ) ကို ရည်ညွှန်းတာပါ။",
              "ဒါကြောင့် ပထမဆုံး လုပ်ရမှာက ငွေကို ကြောက်တာ၊ မုန်းတာ မဟုတ်ဘဲ နားလည်ဖို့ပါ။ ငွေက ကောင်းတာလည်း မဟုတ်၊ ဆိုးတာလည်း မဟုတ် — သုံးတတ်ရင် ကိရိယာ၊ မသုံးတတ်ရင် ဝန်ထုပ်ဝန်ပိုးပဲ။"],
     "takeaway": "ငွေက ပန်းတိုင် မဟုတ် — လွတ်လပ်မှုရဖို့ သုံးတဲ့ ကိရိယာပါ။",
     "apply": "ဒီလ ဝင်ငွေ-ထွက်ငွေ စာရင်း စရေးကြည့်ပါ — ဘယ်လောက် စုနိုင်လဲ အရင်သိမှ Plan ဆွဲနိုင်မယ်။"},
    {"level": "basic", "title": "ဝင်ငွေ နဲ့ ထွက်ငွေ — အရင်ဆုံး တိုင်းတာပါ",
     "body": ["ငွေကြေး စီမံခန့်ခွဲမှုရဲ့ အခြေခံက တိုင်းတာခြင်းပါ။ တစ်လ ဘယ်လောက် ဝင်တယ်၊ ဘယ်လောက် ထွက်တယ် ဆိုတာ မသိဘဲ ဘာမှ ပြင်လို့မရဘူး။ လစာ၊ အပိုဝင်ငွေ၊ လုပ်ငန်းက ဝင်ငွေ — ဝင်ငွေ အားလုံးကို ချရေးပါ။",
              "ထွက်ငွေကိုတော့ အမျိုးအစား ခွဲပါ — စားစရိတ်၊ အိမ်လခ၊ သွားလာစရိတ်၊ ဖုန်းဘေ၊ ပျော်ရွှင်စရိတ်။ တစ်လ အတိအကျ မှတ်ပြီးမှ ဘယ်နေရာမှာ ငွေယိုနေလဲ မြင်ရမယ်။ များသောအားဖြင့် အသေးအဖွား နေ့စဉ်အသုံးတွေက စုစုပေါင်း အများကြီး ဖြစ်သွားတတ်တယ်။",
              "စာရွက် ဒါမှမဟုတ် ဖုန်း Notes နဲ့ပဲ ရတယ် — App အကြီးကြီး မလိုဘူး။ အရေးကြီးတာက တစ်လ ပြည့်အောင် မှတ်ဖို့၊ ပြီးရင် ပြန်ကြည့်ဖို့ပဲ။"],
     "takeaway": "မတိုင်းတာရင် မစီမံနိုင်ဘူး — ဝင်ငွေ-ထွက်ငွေ သိမှ ကျန်တဲ့ အဆင့်တွေ စလို့ရတယ်။",
     "apply": "မနက်ဖြန် စပြီး တစ်လ စာရင်း မှတ်ပါ — ဝင်ငွေ အမျိုးအစားတစ်ခုချင်းစီကို သီးသန့် ခွဲမှတ်ပါ။"},
    {"level": "basic", "title": "Budget ရေးနည်း — 50/30/20 စည်းမျဉ်း",
     "body": ["Budget ဆိုတာ ကိုယ့်ကို ကန့်သတ်ဖို့ မဟုတ် — ငွေကို ဘယ်မှာ သုံးမယ်ဆိုတာ ကြိုတင် ဆုံးဖြတ်ဖို့ပါ။ အလွယ်ဆုံး စည်းမျဉ်းက 50/30/20 — ဝင်ငွေရဲ့ 50% ကို လိုအပ်ချက် (စား၊ နေ၊ သွား)၊ 30% ကို လိုချင်တာ (ပျော်ရွှင်စရိတ်)၊ 20% ကို စုငွေ/အကြွေးဆပ်ဖို့ပါ။",
              "မြန်မာပြည် လက်တွေ့မှာတော့ စားစရိတ်နဲ့ အိမ်လခက 50% ထက် များနေတတ်တယ် — အဲဒါလည်း ရတယ်၊ ဂဏန်းကို ကိုယ့်အခြေအနေနဲ့ ချိန်ညှိပါ။ အရေးကြီးတာက စုငွေ အပိုင်းကို 0% မဖြစ်စေဖို့ပဲ — 5% လေးဖြစ်ဖြစ် စပါ။",
              "Budget ကို လတိုင်း ပြန်စစ်ပါ။ တစ်လ တည်း မှားသွားတာ ပြဿနာ မဟုတ် — သုံးလ ဆက်တိုက် ကျော်နေရင် အဲဒီ အမျိုးအစားကို ပြန်ချိန်ရမယ်။"],
     "takeaway": "Budget ဆိုတာ ငွေကို အမိန့်ပေးတာပါ — ငွေက ကိုယ့်ကို အမိန့်ပေးတာ မဟုတ်ဘူး။",
     "apply": "ဒီလ Budget တစ်ခု ရေးကြည့်ပါ — စုငွေ 10% ကို အရင် ဖယ်ထားပြီး ကျန်တာနဲ့ သုံးပါ။"},
    {"level": "basic", "title": "အရေးပေါ် ငွေ (Emergency Fund)",
     "body": ["အရေးပေါ် ငွေဆိုတာ ရုတ်တရက် ကုန်ကျစရိတ် အတွက် သိမ်းထားတဲ့ ငွေပါ — ဆေးရုံ၊ ဆိုင်ကယ် ပျက်တာ၊ အလုပ်နားရတာ။ ဒီငွေ မရှိရင် အရေးပေါ် ဖြစ်တိုင်း အကြွေးယူရမယ်၊ ဒါမှမဟုတ် ရင်းနှီးထားတာကို ရောင်းရမယ်။",
              "စံကတော့ လစဉ် ထွက်ငွေ ၃–၆ လ စာပါ။ အစမှာ တစ်လ စာလေးပဲ စသိမ်းပါ — ရည်မှန်းချက် ကြီးလွန်းရင် စိတ်ဓာတ်ကျတတ်တယ်။ ရောက်အောင် သိမ်းပြီးရင် ဒီငွေကို ထိလို့မရတဲ့ နေရာမှာ သီးသန့် ထားပါ။",
              "အရေးကြီးဆုံး စည်းမျဉ်း — အရေးပေါ် ငွေကို Trading Account ထဲ မထားပါနဲ့။ Trading ငွေက ဆုံးရှုံးနိုင်တယ်၊ အရေးပေါ် ငွေက ဆုံးရှုံးလို့ မရဘူး။ နှစ်ခုကို လုံးဝ ခွဲထားပါ။"],
     "takeaway": "Emergency Fund က အာမခံပါ — မသုံးရတာ အကောင်းဆုံး၊ မရှိရင် အန္တရာယ်အကြီးဆုံး။",
     "apply": "ရင်းနှီးမြှုပ်နှံမှု Plan နဲ့ မရောဘဲ အရေးပေါ် ငွေ သီးသန့် စသိမ်းပါ — တစ်လ 50,000 Ks လေးကပဲ စပါ။"},
    {"level": "basic", "title": "အကြွေး — ကောင်းတဲ့ အကြွေး၊ ဆိုးတဲ့ အကြွေး",
     "body": ["အကြွေး အားလုံး မဆိုးဘူး။ ဝင်ငွေ တိုးစေတဲ့ အကြွေး (ဥပမာ လုပ်ငန်းအတွက် စက် ဝယ်တာ) က ကောင်းတဲ့ အကြွေးဖြစ်နိုင်တယ်။ ဒါပေမဲ့ စားသုံးဖို့၊ ပျော်ဖို့ ယူတဲ့ အတိုးမြင့် အကြွေးကတော့ အနာဂတ် ဝင်ငွေကို ကြိုသုံးနေတာပါ။",
              "အတိုးဆိုတာ အကြွေးရဲ့ ဈေးပါ — အတိုး 20% နဲ့ ချေးရင် 100,000 Ks ချေးတိုင်း တစ်နှစ်ကို 20,000 Ks အပို ပေးရတယ်။ အတိုးမြင့်လေ၊ အကြွေး ဝန်လေးလေပဲ။ အကြွေး များနေရင် အရင်ဆုံး အတိုးအမြင့်ဆုံး ဟာကို အရင်ဆပ်ပါ (Avalanche နည်း)။",
              "စည်းမျဉ်း တစ်ခုမှတ်ပါ — ဝင်ငွေ မသေချာဘဲ အကြွေးမယူပါနဲ့။ ချေးငွေ ယူမယ်ဆို လစဉ် ပြန်ဆပ်နိုင်တဲ့ ပမာဏကို အရင် တွက်ပါ၊ ပြီးမှ ယူပါ။"],
     "takeaway": "အကြွေးက ဓား — မှန်တဲ့နေရာမှာ သုံးရင် အသုံးဝင်တယ်၊ မှားရင် ကိုယ့်လက် ကိုယ်လှီးမိတယ်။",
     "apply": "အကြွေး ရှိနေရင် စာရင်းချပါ — ဘယ်ဟာ အတိုးအများဆုံးလဲ၊ အဲဒါကို အရင် ရှင်းပါ။"},
    {"level": "basic", "title": "ကိုယ့်ကိုယ်ကို အရင်ပေးပါ (Pay Yourself First)",
     "body": ["လူအများစုက သုံးပြီးမှ ကျန်တာကို စုတယ် — ဒါကြောင့် လကုန်ရင် စုဖို့ ဘာမှ မကျန်ဘူး။ မှန်တဲ့ အစဉ်က ပြောင်းပြန်ပါ — လစာ ရတဲ့နေ့မှာပဲ စုငွေကို အရင် ဖယ်ထားပြီး၊ ကျန်တာနဲ့ပဲ သုံးပါ။",
              "ပမာဏ အရေးမကြီးဘူး — တစ်နေ့ 1,000 Ks လေးဖြစ်ဖြစ် အရေးကြီးတာ အလေ့အကျင့်ပါ။ အလေ့အကျင့် စွဲသွားရင် ပမာဏက သူ့အလိုလို ကြီးလာမယ်။ တစ်နေ့ $1 လောက် အလိုလို စုသွားအောင် လုပ်ထားတာကလည်း ဒီအခြေခံမူအတိုင်းပဲ။",
              "ဖြစ်နိုင်ရင် အလိုအလျောက် လုပ်ထားပါ — လစာ ဝင်တဲ့နေ့ စုငွေ အကောင့်ထဲ အလိုလို ရောက်အောင်။ ကိုယ့်စိတ်ကို ယုံပြီး လုပ်တာထက် စနစ်ကို ယုံတာ ပိုစိတ်ချရတယ်။"],
     "takeaway": "စုတာ သုံးပြီးမှ မဟုတ် — ရတဲ့နေ့မှာပဲ အရင် ဖယ်တာပါ။",
     "apply": "လစာ ရတဲ့နေ့ စုငွေ ဖယ်ဖို့ သတိပေးချက် ထားပါ — ဒါမှမဟုတ် DCA လို အလိုအလျောက် ဖြစ်အောင် လုပ်ပါ။"},
    {"level": "basic", "title": "ငွေကြေးပန်းတိုင် သတ်မှတ်နည်း (SMART Goals)",
     "body": ["ပန်းတိုင် မရှိဘဲ စုတာက ဦးတည်ရာ မရှိဘဲ လမ်းလျှောက်တာနဲ့ တူတယ် — ပင်ပန်းပြီး ဘယ်ရောက်မှန်း မသိဘူး။ ကောင်းတဲ့ ပန်းတိုင်က SMART ဖြစ်ရမယ် — တိကျတယ် (Specific)၊ တိုင်းတာနိုင်တယ် (Measurable)၊ ဖြစ်နိုင်တယ် (Achievable)၊ သက်ဆိုင်တယ် (Relevant)၊ အချိန်ကန့်သတ်ချက် ရှိတယ် (Time-bound)။",
              "ဥပမာ — 'ငွေစုမယ်' ဆိုတာ ပန်းတိုင် မဟုတ်။ '၆ လ အတွင်း အရေးပေါ် ငွေ 600,000 Ks စုမယ်' ဆိုတာက ပန်းတိုင်ပါ။ အချိန်နဲ့ ပမာဏ ပါမှ တိုးတက်မှု တိုင်းတာနိုင်မယ်။",
              "ပန်းတိုင်ကို သုံးဆင့် ခွဲပါ — အတို (၃ လအတွင်း)၊ အလယ် (၁–၃ နှစ်)၊ အရှည် (၅ နှစ် အထက်)။ ကလေးရဲ့ ပညာရေး ရန်ပုံငွေလို အရှည် ပန်းတိုင်က အစောဆုံး စရမယ့် ဟာပါ။"],
     "takeaway": "ပန်းတိုင် မရေရာရင် ငွေစုတာ ကြာရှည်မခံဘူး — အချိန်နဲ့ ပမာဏ ပါမှ အလုပ်ဖြစ်တယ်။",
     "apply": "ပန်းတိုင် ၃ ခု ချရေးပါ — တစ်ခု အတို၊ တစ်ခု အလယ်၊ တစ်ခု အရှည်။ ပမာဏနဲ့ ရက်စွဲ ထည့်ပါ။"},
    {"level": "basic", "title": "ဘဏ် အကောင့်နဲ့ ငွေသိမ်းနည်း",
     "body": ["ငွေကို အိမ်မှာ သိမ်းတာထက် ဘဏ်မှာ သိမ်းတာ ပိုလုံခြုံတယ် — ခိုးမှု၊ မီး၊ ရေကြီး အန္တရာယ်က ကာကွယ်တယ်။ Savings Account က အတိုး နည်းနည်းရတယ်၊ ထုတ်ဖို့လည်း လွယ်တယ်။ Fixed Deposit က အတိုး ပိုရတယ်၊ ဒါပေမဲ့ သတ်မှတ်ချိန် အထိ ထုတ်လို့မရဘူး။",
              "အကောင့်ကို ရည်ရွယ်ချက်အလိုက် ခွဲပါ — နေ့စဉ်သုံး အကောင့်၊ အရေးပေါ် ငွေ အကောင့်၊ စုငွေ အကောင့်။ ရောထားရင် ဘယ်ငွေ ဘယ်အတွက် မှန်း မသိတော့ဘဲ သုံးမိသွားတတ်တယ်။",
              "သတိထားရမှာက ဘဏ်အတိုးက Inflation ထက် နည်းတတ်တယ် — ဆိုလိုတာက ဘဏ်မှာ သိမ်းထားတဲ့ ငွေရဲ့ ဝယ်နိုင်စွမ်းက တစ်ဖြည်းဖြည်း ကျသွားတယ်။ ဒါကြောင့် အရေးပေါ် ငွေနဲ့ အတိုစုငွေကိုပဲ ဘဏ်မှာထားပြီး၊ အရှည်အတွက် ရင်းနှီးမြှုပ်နှံမှုကို စဉ်းစားရမယ်။"],
     "takeaway": "ဘဏ်က ငွေသိမ်းဖို့ နေရာကောင်းပါ — ဒါပေမဲ့ ချမ်းသာဖို့ နေရာ မဟုတ်ဘူး။",
     "apply": "Trading ငွေ၊ အရေးပေါ် ငွေ၊ နေ့စဉ်သုံးငွေ — သုံးခုကို ခွဲထားပြီးပြီလား စစ်ပါ။"},
    # ---------- INTERMEDIATE (အလယ်အလတ်) ----------
    {"level": "inter", "title": "Inflation — ငွေတန်ဖိုး တိတ်တိတ်လေး ကျဆင်းခြင်း",
     "body": ["Inflation ဆိုတာ စျေးနှုန်း တက်လာပြီး ငွေရဲ့ ဝယ်နိုင်စွမ်း ကျသွားတာပါ။ ဒီနေ့ 100,000 Ks နဲ့ ဝယ်နိုင်တာ ၅ နှစ်ကြာရင် 100,000 Ks တည်းနဲ့ ဝယ်မရတော့ဘူး။ ငွေကို အိမ်မှာ ဒီအတိုင်း သိမ်းထားရင် တန်ဖိုး တိတ်တိတ်လေး လျော့နေတာပါ။",
              "ဒါကြောင့် 'အတိုးရတဲ့ နေရာမှာ ထားရင် လုံခြုံတယ်' ဆိုတာ တစ်ဝက်ပဲ မှန်တယ် — အတိုး 5% ရပြီး Inflation 10% ဆိုရင် တကယ့် တန်ဖိုး (Real Return) က -5% ဖြစ်နေတယ်။ ငွေကြေး ဆုံးဖြတ်ချက် တိုင်းကို Inflation နှုတ်ပြီးမှ တွက်ပါ။",
              "မြန်မာပြည်မှာ ကျပ်ငွေ တန်ဖိုး အတက်အကျက ကြီးတယ် — ဒါကြောင့် ငွေကို တစ်မျိုးတည်း (ကျပ်ငွေသက်သက်) ကိုင်ထားတာက Risk တစ်မျိုးပါ။ ရွှေ၊ ဒေါ်လာ၊ ရင်းနှီးမြှုပ်နှံမှုတွေနဲ့ ခွဲထားတာက Inflation ဒဏ်ကို လျှော့ပေးတယ်။"],
     "takeaway": "ငွေ မတိုးတာက ပြဿနာ မဟုတ် — ငွေတန်ဖိုး ကျသွားတာက ပြဿနာပါ။",
     "apply": "စုငွေရဲ့ အတိုးနှုန်းနဲ့ ဈေးတက်နှုန်းကို နှိုင်းကြည့်ပါ — Real Return အပေါင်း ဖြစ်နေလား။"},
    {"level": "inter", "title": "Compound Interest — အတိုးအပေါ် အတိုး",
     "body": ["Compound Interest ဆိုတာ အတိုးကနေ အတိုး ထပ်ရတာပါ — မူရင်း ငွေအပေါ်မှာရော၊ ရပြီးသား အတိုးအပေါ်မှာပါ အတိုး ထပ်ရတယ်။ ပထမ နှစ်တွေမှာ နှေးတယ်၊ ဒါပေမဲ့ အချိန်ကြာလာရင် ဆတိုးတက်လာတယ် — ဒါကြောင့် အစောဆုံး စတာက အရေးအကြီးဆုံးပါ။",
              "Rule of 72 ကို မှတ်ပါ — 72 ကို အတိုးနှုန်းနဲ့ စားရင် ငွေ နှစ်ဆ ဖြစ်ဖို့ ဘယ်နှစ် နှစ်ကြာမယ် သိရတယ်။ အတိုး 10% ဆို 7.2 နှစ်၊ 6% ဆို 12 နှစ်။ ငွေ နှစ်ဆ ဖြစ်ဖို့ အချိန်က အတိုးနှုန်းပေါ်မှာ မူတည်တယ်။",
              "တစ်နေ့ $1 လောက် ပုံမှန် စုတဲ့ Plan က ဒီအခြေခံမူပဲ — ပမာဏသေးပေမယ့် နှစ် ၁၀–၂၀ Compound ဖြစ်သွားရင် ကွာခြားချက် ကြီးသွားမယ်။ အရေးကြီးတာ ပမာဏ မဟုတ် — အချိန်နဲ့ အဆက်မပြတ် လုပ်ခြင်းပါ။"],
     "takeaway": "Compound Interest က အချိန်ရဲ့ မိတ်ဆွေပါ — စောစော စလိုက်တာ နောက်ကျ စတာထက် အမြဲ သာတယ်။",
     "apply": "ပုံမှန် စုနေတဲ့ Plan ကို ရပ်မပစ်ပါနဲ့ — ငွေ နည်းနည်းလေးက အချိန်နဲ့ ပေါင်းရင် အင်အားကြီးတယ်။"},
    {"level": "inter", "title": "Risk vs Return — အခမဲ့ နေ့လည်စာ မရှိဘူး",
     "body": ["ငွေကြေးလောကရဲ့ အခြေခံသဘောက Risk များလေ Return များနိုင်လေ — ဒါပေမဲ့ 'နိုင်လေ' ဆိုတာ အာမခံချက် မဟုတ်ဘူး။ Risk မြင့်တဲ့ ရင်းနှီးမြှုပ်နှံမှုက အမြတ်များနိုင်သလို အရှုံးလည်း များနိုင်တယ်။ အမြတ် များမယ် အာမခံပြီး Risk မရှိဘူး ဆိုရင် လိမ်ညာနေတာပဲ။",
              "Risk နှစ်မျိုး ခွဲခြားပါ — Risk Tolerance (စိတ်ပိုင်းဆိုင်ရာ ခံနိုင်ရည်) နဲ့ Risk Capacity (ငွေကြေးအရ ခံနိုင်ရည်)။ အသက် ၂၀ မှာ Risk များများ ယူနိုင်တယ် (အချိန် ရှိတယ်)၊ အသက် ၆၀ မှာတော့ မယူနိုင်တော့ဘူး။",
              "Trading မှာ ဒီစည်းမျဉ်းတွေက အတူတူပဲ — Risk 1% ပဲ ယူတာ၊ R:R 1:2၊ Position တစ်ခု တည်း။ ဒီစည်းမျဉ်းတွေက Trading မှာရော၊ ရင်းနှီးမြှုပ်နှံမှု အားလုံးမှာပါ အတူတူပဲ။"],
     "takeaway": "Return မြင့်တယ် ဆိုတိုင်း ကောင်းတာ မဟုတ် — ဘယ် Risk နဲ့ ရတာလဲ အရင် မေးပါ။",
     "apply": "ရင်းနှီးမြှုပ်နှံမှု တစ်ခုကို ကြည့်တိုင်း 'အရှုံးဆုံး ဘယ်လောက် ဖြစ်နိုင်လဲ' လို့ အရင် မေးပါ။"},
    {"level": "inter", "title": "Diversification — ကြက်ဥ အားလုံး တစ်ခြင်းထဲ မထည့်နဲ့",
     "body": ["Diversification ဆိုတာ Risk ကို ခွဲထားတာပါ — Stock တစ်ခု တည်း၊ Crypto တစ်ခု တည်း၊ ရွှေ တစ်ခုတည်း ဆိုရင် အဲဒါတစ်ခု ကျသွားတာနဲ့ အကုန် ထိတယ်။ မတူတဲ့ အမျိုးအစားတွေ ခွဲထားရင် တစ်ခုကျနေချိန် နောက်တစ်ခုက ထိန်းပေးနိုင်တယ်။",
              "ခွဲတာ နှစ်ဆင့် ရှိတယ် — အမျိုးအစားအလိုက် (ငွေ၊ Stock၊ ရွှေ၊ Crypto) နဲ့ အမျိုးအစားထဲမှာ (Stock အမျိုးမျိုး၊ Crypto အမျိုးမျိုး)။ ဥပမာ — Coin အမျိုးမျိုး ခွဲထားတဲ့ DCA Plan (BTC 50% / ETH 30% / SOL 20%) ဆိုတာ ဒီမူအတိုင်းပဲ။",
              "ဒါပေမဲ့ အလွန်အကျွံ ခွဲတာလည်း မကောင်းဘူး — ၂၀ မျိုး ခွဲထားရင် ဘာတစ်ခုမှ သေချာ မသိတော့ဘူး။ ကိုယ် နားလည်တဲ့ အရာ ၄–၈ မျိုးလောက်၊ ကိုယ် တိုင်းတာနိုင်တဲ့ ပမာဏနဲ့ ခွဲတာက လုံလောက်တယ်။"],
     "takeaway": "Diversification က အရှုံးကို ပျောက်စေတာ မဟုတ် — အရှုံးကို ခံနိုင်ရည်ရှိအောင် လုပ်ပေးတာပါ။",
     "apply": "ကိုယ့် ပိုင်ဆိုင်မှု စာရင်း ချပါ — တစ်နေရာတည်းမှာ ဘယ်လောက် စုနေလဲ စစ်ပါ။"},
    {"level": "inter", "title": "Stock, Bond, ETF, ရွှေ, Crypto — ပိုင်ဆိုင်မှု အမျိုးအစားများ",
     "body": ["Stock က ကုမ္ပဏီတစ်ခု အစိတ်အပိုင်း ပိုင်ဆိုင်တာပါ — ကုမ္ပဏီ ကြီးထွားရင် ဈေးတက်တယ်၊ အမြတ်ဝေစု ရနိုင်တယ်။ Bond က ချေးငွေ — အတိုး ရတယ်၊ Risk နည်းတယ်၊ Return လည်း နည်းတယ်။ ETF က Stock အများကြီးကို တစ်စုတည်း ဝယ်တာ — S&P 500 ETF ဆိုရင် အမေရိကန် ကုမ္ပဏီကြီး ၅၀၀ လုံးကို တစ်ပြိုင်တည်း ပိုင်တယ်။",
              "ရွှေက တန်ဖိုး ထိန်းတဲ့ ပစ္စည်း — ဈေး တက်တာ နှေးတယ်၊ ဒါပေမဲ့ အကျပ်အတည်း ချိန်မှာ တန်ဖိုး မပျောက်ဘူး။ Crypto က အသစ်၊ အတက်အကျ အကြီးဆုံး — အမြတ် များနိုင်သလို တစ်ဝက် ကျသွားတာလည်း ဖြစ်နိုင်တယ်။",
              "အမျိုးအစားတိုင်းမှာ သူ့နေရာနဲ့သူ ရှိတယ် — အရေးကြီးတာ တစ်ခုတည်းကို အားကိုးတာ မဟုတ်ဘဲ ကိုယ့်အသက်၊ ပန်းတိုင်၊ Risk ခံနိုင်ရည်နဲ့ ကိုက်အောင် ခွဲထားဖို့ပါ။"],
     "takeaway": "ပိုင်ဆိုင်မှု တစ်ခုချင်းစီက ကိရိယာတစ်မျိုးပါ — ဘယ်ကိရိယာကို ဘယ်အလုပ်မှာ သုံးမလဲ သိဖို့လိုတယ်။",
     "apply": "Tab 2 မှာ S&P 500 နဲ့ ရွှေဈေး နေ့တိုင်း ကြည့်နေတာ — အဲဒါတွေက ကိုယ့် Portfolio ရဲ့ အစိတ်အပိုင်းတွေပဲ။ (SPCX ကတော့ S&P 500 မဟုတ်၊ SpaceX Perp ပါ)"},
    {"level": "inter", "title": "အခွန် အခြေခံ — အခွန်က Return ကို စားတယ်",
     "body": ["အခွန်ဆိုတာ ရင်းနှီးမြှုပ်နှံမှု Return ရဲ့ အစိတ်အပိုင်းတစ်ခုကို ယူသွားတာပါ။ အမြတ် 20% ရပြီး အခွန် 10% ပေးရရင် လက်ထဲ 18% ပဲ ကျန်တယ်။ ဒါကြောင့် ရင်းနှီးမြှုပ်နှံမှု ဆုံးဖြတ်တိုင်း အခွန်ပြီးတဲ့ Return (After-tax Return) ကို တွက်ပါ။",
              "မြန်မာပြည်မှာ ပုဂ္ဂိုလ် ရင်းနှီးမြှုပ်နှံသူတွေအတွက် အရင်းအနှီး အမြတ် အခွန် စနစ်က ရှင်းလင်းမှု မရှိသေးဘူး — ဒါပေမဲ့ ဝယ်ဈေး၊ ရောင်းဈေး၊ ရက်စွဲ မှတ်တမ်း ထားတာက အမြဲ မှန်တယ်။ ဥပဒေ ပြောင်းရင် မှတ်တမ်း ရှိမှ အဆင်ပြေမယ်။",
              "စည်းမျဉ်း တစ်ခု — အခွန် ရှောင်ဖို့ ရင်းနှီးမြှုပ်နှံမှု မရွေးပါနဲ့။ ကောင်းတဲ့ ရင်းနှီးမြှုပ်နှံမှုက အခွန်နည်းတာ မဟုတ် — Return ကောင်းပြီး Risk သင့်တာပါ။"],
     "takeaway": "အခွန်က Return ရဲ့ အစိတ်အပိုင်းပါ — အခွန်မပါတဲ့ Return ကို ဘယ်တော့မှ ယူဆမတွက်နဲ့။",
     "apply": "Trade နဲ့ ရင်းနှီးမြှုပ်နှံမှု မှတ်တမ်း (Diary) ကို သေချာ ထားပါ — အခွန် ကိစ္စ ပေါ်လာရင် လိုမယ်။"},
    {"level": "inter", "title": "အာမခံ (Insurance) — ပျက်စီးခြင်းကနေ ကာကွယ်တာ",
     "body": ["အာမခံဆိုတာ ရင်းနှီးမြှုပ်နှံမှု မဟုတ် — ကာကွယ်မှုပါ။ ဆေးရုံ တစ်ခါ တက်ရင် သိန်းဆယ်ချီ ကုန်နိုင်တယ်၊ အဲဒါကို ကာကွယ်ဖို့ အာမခံ ရှိတယ်။ အာမခံ မရှိဘဲ အဲဒီလို ကုန်ကျစရိတ် ဖြစ်လာရင် စုထားသမျှ အကုန် ပျောက်သွားနိုင်တယ်။",
              "အာမခံ ဝယ်တဲ့ စည်းမျဉ်း — မခံနိုင်တဲ့ ဆုံးရှုံးမှု (ဆေးရုံကြီး၊ အသက်ဆုံးရှုံးမှု) ကိုပဲ အာမခံပါ။ သေးငယ်တဲ့ ဆုံးရှုံးမှု (ဖုန်း ပျက်တာ) ကို အာမခံဖို့ ငွေ မသုံးပါနဲ့ — အဲဒါကို ကိုယ်တိုင် ခံနိုင်တယ်။",
              "အာမခံကို ရင်းနှီးမြှုပ်နှံမှုနဲ့ ရောထားတဲ့ Product တွေ သတိထားပါ — အတိုးလည်း နည်းတယ်၊ ကာကွယ်မှုလည်း မပြည့်ဘူး၊ နှစ်ခုလုံးမှာ အရှုံးဖြစ်တတ်တယ်။"],
     "takeaway": "အာမခံက ချမ်းသာဖို့ မဟုတ် — ဆင်းရဲသွားခြင်းကနေ ကာကွယ်ဖို့ပါ။",
     "apply": "မိသားစုမှာ ဆေးရုံ ကုန်ကျစရိတ် ဖြစ်လာရင် ဘယ်က ပေးမလဲ တွေးကြည့်ပါ — အဖြေ မရှိရင် အာမခံ စဉ်းစားပါ။"},
    {"level": "inter", "title": "အနာဂတ် အတွက် စုနည်း — ပင်စင် စီမံကိန်း",
     "body": ["ပင်စင်ဆိုတာ အသက်ကြီးမှ စဉ်းစားရမယ့် ကိစ္စ မဟုတ် — စောစော စမှ အလုပ်ဖြစ်တယ်။ ၂၅ နှစ်မှာ လစဉ် နည်းနည်းစုတာက ၄၅ နှစ်မှာ များများ စုတာထက် ပိုထိရောက်တယ် — Compound Interest ကြောင့်ပါ။",
              "မြန်မာပြည်မှာ ပင်စင် စနစ် အားနည်းတယ် — အစိုးရ ပင်စင်ကို အားကိုးလို့ မရဘူး။ ကိုယ့်ဘာသာ စုရမယ်။ ရည်မှန်းချက်က အသက် ၆၀ မှာ လစဉ် ထွက်ငွေ ၁၀–၁၅ နှစ် စာ ရှိဖို့ပါ။",
              "အရေးကြီးဆုံးက သားသမီးကို အားကိုးမယ်ဆိုတဲ့ Plan မဟုတ်ဘူး — ကိုယ့်အနာဂတ်ကို ကိုယ်တိုင် ပြင်ဆင်ထားမှ သားသမီးကိုလည်း ဝန်မဖြစ်စေဘူး။"],
     "takeaway": "ပင်စင်အတွက် အကောင်းဆုံး အချိန်က အနှစ် ၂၀ အလိုတုန်းကပါ — ဒုတိယ အကောင်းဆုံးအချိန်က ဒီနေ့ပါ။",
     "apply": "ကလေးအတွက် စုသလို ကိုယ့်အတွက်လည်း အရှည် စုငွေ သီးသန့် စဉ်းစားပါ — ပမာဏ နည်းနည်းလေးကပဲ စပါ။"},
    # ---------- ADVANCED (အဆင့်မြင့်) ----------
    {"level": "adv", "title": "Asset Allocation — ငွေကို ဘယ်လို ခွဲထားမလဲ",
     "body": ["Asset Allocation ဆိုတာ ပိုင်ဆိုင်မှု အမျိုးအစားတွေကြား ငွေကို ဘယ်လို ခွဲထားမလဲဆိုတဲ့ ဆုံးဖြတ်ချက်ပါ — Stock ဘယ်လောက်၊ Bond/ငွေ ဘယ်လောက်၊ ရွှေ/Crypto ဘယ်လောက်။ ဒီဆုံးဖြတ်ချက်တစ်ခုတည်းက ရင်းနှီးမြှုပ်နှံမှု အောင်မြင်မှု 80% လောက် ကို ဆုံးဖြတ်တယ်။",
              "အလွယ်ဆုံး စည်းမျဉ်းက 100−အသက် — အသက် ၃၀ ဆို Stock 70%၊ Bond/ငွေ 30%။ အသက်ကြီးလာရင် Stock လျှော့ပြီး လုံခြုံတဲ့ နေရာ တိုးပါ။ ဒါက စမှတ်ပဲ — ကိုယ့် Risk ခံနိုင်ရည်နဲ့ ပန်းတိုင်နဲ့ ချိန်ညှိပါ။",
              "မြန်မာပြည် လက်တွေ့မှာတော့ Bond စျေးကွက် မရှိသလောက်ပဲ — ဒါကြောင့် လုံခြုံတဲ့ အပိုင်းကို ဘဏ် Fixed Deposit၊ ရွှေ၊ ဒေါ်လာနဲ့ အစားထိုးရတယ်။ အရေးကြီးတာက Stock/Crypto လို Risk များတဲ့ အပိုင်းကို ကိုယ့် စုစုပေါင်းရဲ့ အစိတ်အပိုင်းတစ်ခုအဖြစ်ပဲ ထားဖို့ပါ။"],
     "takeaway": "ဘာဝယ်လဲ ဆိုတာထက် ဘယ်လို ခွဲထားလဲ ဆိုတာက ပိုအရေးကြီးတယ်။",
     "apply": "ကိုယ့် ပိုင်ဆိုင်မှု အားလုံးကို Stock / Crypto / ရွှေ / ငွေ ဆိုပြီး ရာခိုင်နှုန်း ချရေးကြည့်ပါ။"},
    {"level": "adv", "title": "Rebalancing — ခွဲတမ်းကို ပြန်ညှိခြင်း",
     "body": ["Rebalancing ဆိုတာ ခွဲတမ်း (Allocation) ကို မူလ အချိုးအတိုင်း ပြန်ညှိတာပါ။ Stock တက်သွားလို့ 70% ကနေ 85% ဖြစ်သွားရင် Stock နည်းနည်း ရောင်းပြီး ငွေ/ရွှေ ဝယ်ပါ။ ဒါက 'ဈေးတက်တာ ရောင်း၊ ဈေးကျတာ ဝယ်' ဆိုတဲ့ စည်းမျဉ်းကို အလိုအလျောက် လုပ်ပေးတယ်။",
              "ဘယ်လောက် ကြာကြာ လုပ်မလဲ — တစ်နှစ် တစ်ကြိမ် ဒါမှမဟုတ် နှစ်ကြိမ်လောက်ဆို လုံလောက်တယ်။ ခဏခဏ ပြန်ညှိတာက အချိန်ကုန်ပြီး စိတ်ရှုပ်စေတယ်။ ခွဲတမ်း 5% ကျော် လွဲသွားမှ ပြန်ညှိပါ။",
              "DCA Plan ကိုလည်း ဒီမျက်စိနဲ့ ကြည့်ပါ — BTC 50% လို့ သတ်မှတ်ထားပေမဲ့ BTC တက်သွားရင် 60% ဖြစ်သွားနိုင်တယ်။ တစ်နှစ်တစ်ခါ ခွဲတမ်း ပြန်စစ်ပြီး ပြန်ညှိဖို့ စဉ်းစားပါ။"],
     "takeaway": "Rebalancing က ဈေးတက်တာ ရောင်းပြီး ဈေးကျတာ ဝယ်ဖို့ အတင်းလုပ်ပေးတဲ့ စနစ်ပါ။",
     "apply": "တစ်နှစ်တစ်ခါ (ဥပမာ နှစ်သစ်မှာ) ကိုယ့် Portfolio ခွဲတမ်း ပြန်စစ်မယ်လို့ မှတ်ထားပါ။"},
    {"level": "adv", "title": "Valuation အခြေခံ — P/E, PEG, P/B",
     "body": ["Valuation ဆိုတာ Stock တစ်ခု စျေးသင့်သလား စစ်တာပါ။ P/E က ဈေး ÷ အမြတ် — နည်းလေ စျေးသက်သာလေ။ Forward P/E က နောက်နှစ် အမြတ်နဲ့ တွက်တာ — အမြတ် တိုးမယ်လို့ မျှော်လင့်ရင် Forward P/E က ပိုနည်းနေမယ်။",
              "PEG က P/E ကို Growth နဲ့ နှိုင်းတာ — PEG 1 အောက်ဆို Growth နဲ့ ယှဉ်ရင် စျေးသက်သာတယ်။ P/B က ဈေး ÷ စာရင်းဝင် တန်ဖိုး — ကုမ္ပဏီရဲ့ ပိုင်ဆိုင်မှုနဲ့ ယှဉ်ပြီး စျေးကြီးလား စစ်တယ်။",
              "ဒါပေမဲ့ ဂဏန်းတစ်ခုတည်း မကြည့်ပါနဲ့ — P/E နိမ့်တဲ့ Stock က ကုမ္ပဏီ ဒုက္ခရောက်နေလို့ စျေးပေါတာလည်း ဖြစ်နိုင်တယ်။ လုပ်ငန်းတူတဲ့ ကုမ္ပဏီတွေနဲ့ နှိုင်းပါ၊ Growth နဲ့ တွဲကြည့်ပါ။ Tab 2 မှာရှိတဲ့ ဝယ်ခင် Checklist က ဒါကို အလိုလို စစ်ပေးနေတာပါ။"],
     "takeaway": "စျေးပေါတိုင်း တန်တာ မဟုတ် — ဘာကြောင့် ပေါလဲ အရင် မေးပါ။",
     "apply": "Tab 2 မှာ NVDA နဲ့ SNDK ကို ပြောင်းကြည့်ပြီး P/E နဲ့ PEG နှိုင်းကြည့်ပါ။"},
    {"level": "adv", "title": "DCA အဆင့်မြင့် — ဘယ်အချိန်မှာ DCA က အနိုင်ရလဲ",
     "body": ["DCA က ဈေး အတက်အကျ ရှိတဲ့ ဈေးကွက်မှာ အကောင်းဆုံး အလုပ်ဖြစ်တယ် — ဈေးကျနေချိန် ပိုများများ ရတယ်၊ ဈေးတက်နေချိန် နည်းနည်း ရတယ်၊ ပျမ်းမျှ ဝယ်ဈေး သက်သာသွားတယ်။ ဈေး တစ်ဖက်တည်း တက်နေတဲ့ ဈေးကွက်မှာတော့ တစ်ခါတည်း ဝယ်တာ (Lump Sum) က သမိုင်းအရ ပိုအမြတ်များတယ်။",
              "ဒါပေမဲ့ လူအများစုအတွက် DCA က ပိုကောင်းတယ် — အကြောင်းက စိတ်ပိုင်းဆိုင်ရာပါ။ Lump Sum ဝယ်ပြီး ဈေးကျသွားရင် စိတ်ဓာတ်ကျပြီး ရောင်းပစ်တတ်တယ်။ DCA က အဲဒီ အမှားကို ကာကွယ်ပေးတယ်။",
              "Value Averaging က DCA ရဲ့ အဆင့်မြင့် ဗားရှင်း — ဈေးကျရင် ပိုဝယ်တယ်၊ ဈေးတက်ရင် လျှော့ဝယ်တယ်။ ဒါပေမဲ့ စည်းမျဉ်း ရှုပ်တယ် — အခြေခံ DCA ကို အရင် ၁ နှစ် လုပ်ပြီးမှ စဉ်းစားပါ။"],
     "takeaway": "DCA က အမြတ်အများဆုံး နည်းလမ်း မဟုတ် — အမှားအနည်းဆုံး နည်းလမ်းပါ။",
     "apply": "DCA ကို ဆက်လုပ်ပါ — ဈေးကျတဲ့ လတွေက အကောင်းဆုံး ဝယ်ချိန်တွေ ဖြစ်နေတာကို မှတ်ထားပါ။"},
    {"level": "adv", "title": "Behavioral Finance — စိတ်က ငွေကို ဘယ်လို ခိုးသလဲ",
     "body": ["လူတွေက ဆင်ခြင်တုံတရားနဲ့ ဆုံးဖြတ်တယ်လို့ ထင်ပေမဲ့ တကယ်တော့ စိတ်ခံစားမှုနဲ့ အမှားတွေက ဆုံးဖြတ်ချက် အများစုကို လွှမ်းမိုးတယ်။ Loss Aversion — အရှုံး $100 ရဲ့ နာကျင်မှုက အမြတ် $100 ရဲ့ ပျော်ရွှင်မှုထက် ၂ ဆ ပိုတယ်။ ဒါကြောင့် လူတွေက အရှုံး Trade ကို ကြာကြာ ကိုင်ထားပြီး အမြတ် Trade ကို စောစော ရောင်းပစ်တတ်တယ်။",
              "Anchoring — ဝယ်ဈေးကို စွဲလမ်းနေတာ။ 'ဝယ်တုန်းက $200 ပေးခဲ့တာ၊ $200 ပြန်ရောက်မှ ရောင်းမယ်' ဆိုတာ Anchoring ပဲ — ဈေးကွက်က ကိုယ့် ဝယ်ဈေးကို ဂရုမစိုက်ဘူး။ Herding — လူအများ လုပ်တာကို လိုက်လုပ်တာ၊ FOMO ရဲ့ အရင်းခံပါ။",
              "ကာကွယ်နည်းက စနစ်ပါ — စည်းမျဉ်း ရေးထားပြီး အလိုအလျောက် လုပ်တာ (DCA လို)၊ Checklist သုံးတာ၊ Diary ရေးတာ။ စိတ်ကို ယုံလို့ မရဘူး — စနစ်ကို ယုံပါ။ Tab 4 ရဲ့ Psychology ဆောင်းပါးတွေက ဒီအကြောင်းတွေပဲ။"],
     "takeaway": "ဈေးကွက်မှာ အကြီးဆုံး ရန်သူက ဈေးကွက် မဟုတ် — ကိုယ့်စိတ်ပဲ။",
     "apply": "နောက် Trade မဝင်ခင် Tab 4 ရဲ့ Discipline Checklist ကို အမြဲ စစ်ပါ — အဲဒါက စိတ်အမှားကို ဖမ်းတဲ့ ကွန်ရက်ပါ။"},
    {"level": "adv", "title": "Real Estate vs Financial Assets — အိမ် နဲ့ ရင်းနှီးမြှုပ်နှံမှု",
     "body": ["အိမ်က နေဖို့ ဝယ်တာနဲ့ ရင်းနှီးမြှုပ်နှံဖို့ ဝယ်တာ မတူဘူး။ နေဖို့ အိမ်က စိတ်ချမ်းသာမှု ပေးတယ်၊ ဒါပေမဲ့ ငွေ ပြန်မပေးဘူး — အခွန်၊ ပြုပြင်စရိတ်၊ ထိန်းသိမ်းစရိတ် ကုန်တယ်။ ရင်းနှီးမြှုပ်နှံဖို့ အိမ်ဆိုရင်တော့ ငှားရမ်းခ Return နဲ့ ဈေးတက်မှုကို တွက်ရမယ်။",
              "အိမ်ခြံမြေရဲ့ အားနည်းချက်က Liquidity ပါ — ရောင်းဖို့ လနဲ့ ချီ ကြာနိုင်တယ်၊ အပိုင်းလိုက် ရောင်းလို့မရဘူး။ Stock/ETF က တစ်စိတ်တစ်ပိုင်း ရောင်းလို့ရတယ်၊ တစ်ရက်အတွင်း ငွေရတယ်။",
              "မြန်မာပြည်မှာ မြေဈေးက သမိုင်းအရ တက်တယ် — ဒါပေမဲ့ အဲဒါက အိမ်ဝယ်ဖို့ အကြောင်းပြချက် မဟုတ်။ ကိုယ် နေမယ့် အိမ် ဝယ်တာက ဘဝ ဆုံးဖြတ်ချက်၊ ရင်းနှီးမြှုပ်နှံဖို့ ဝယ်တာက ငွေကြေး ဆုံးဖြတ်ချက် — နှစ်ခုကို ရောမတွက်ပါနဲ့။"],
     "takeaway": "နေဖို့ အိမ်က ဘဝလိုအပ်ချက်ပါ — ရင်းနှီးမြှုပ်နှံမှုလို့ ခေါင်းစဉ်တပ်ပြီး ဝယ်တာ မဟုတ်ဘူး။",
     "apply": "အိမ် ဝယ်ဖို့ စဉ်းစားနေရင် ငှားရမ်းခ Return (တစ်နှစ် ငှားခ ÷ ဝယ်ဈေး) ကို အရင် တွက်ကြည့်ပါ။"},
    {"level": "adv", "title": "Side Income / Business — အပိုဝင်ငွေ လုပ်ငန်းက သင်ခန်းစာ",
     "body": ["Side Income ရဲ့ ရည်ရွယ်ချက်က ဝင်ငွေ လမ်းကြောင်း တစ်ခု ထပ်တိုးဖို့ပါ — လစာ တစ်ခုတည်းကို အားကိုးနေရင် အဲဒါ ရပ်သွားတာနဲ့ အကုန် ရပ်သွားမယ်။ ဥပမာ — အွန်လိုင်း ဝန်ဆောင်မှု ရောင်းတဲ့ လုပ်ငန်းငယ် တစ်ခု၊ ဖောက်သည် တစ်ယောက်ချင်းစီက လစဉ် ဝင်ငွေ နည်းနည်း၊ အမြတ် နည်းနည်း — ဒါပေမဲ့ ဖောက်သည် များလာရင် ဒုတိယ လစာ တစ်ခု ဖြစ်သွားတယ်။",
              "လုပ်ငန်း ချဲ့ဖို့ စည်းမျဉ်း — အရင် အမြတ်ရတဲ့ ပုံစံကို သေချာအောင် လုပ်ပါ၊ ပြီးမှ ချဲ့ပါ။ ဖောက်သည် များလာရင် လစဉ် အမြတ်က ဒုတိယ လစာ တစ်ခု ဖြစ်သွားနိုင်တယ်။ ဒါပေမဲ့ ဖောက်သည် မတိုးဘဲ ကြော်ငြာဖိုးပဲ တိုးနေရင် ရပ်ပြီး ပြန်စဉ်းစားပါ။",
              "အရေးကြီးဆုံးက လုပ်ငန်းငွေနဲ့ ကိုယ်ပိုင်ငွေ ခွဲထားဖို့ပါ — ရောင်းရငွေ အားလုံးကို သုံးပစ်လိုက်ရင် လုပ်ငန်း ကြီးထွားဖို့ ငွေ မကျန်ဘူး။ အမြတ်ရဲ့ တစ်စိတ်တစ်ပိုင်းကို လုပ်ငန်းထဲ ပြန်ထည့်ပါ (ဥပမာ ပစ္စည်း ထပ်ဝယ်ဖို့)၊ တစ်စိတ်တစ်ပိုင်းကိုပဲ ကိုယ်သုံးပါ။"],
     "takeaway": "Side Income က ချမ်းသာဖို့ လမ်းမဟုတ် — လစာ တစ်ခုတည်းပေါ် မှီခိုမှုကို လျှော့ဖို့ လမ်းပါ။",
     "apply": "အပိုဝင်ငွေ လုပ်ငန်းရဲ့ လစဉ် အမြတ်/အရှုံး စာရင်း သီးသန့် ထားပါ — ဖောက်သည် အရေအတွက်နဲ့ အမြတ်ကို လတိုင်း ပြန်စစ်ပါ။"},
    {"level": "adv", "title": "မိသားစု ငွေကြေး စီမံခန့်ခွဲမှု — ကလေးတွေအတွက်",
     "body": ["မိသားစု ငွေကြေးရဲ့ အဓိက ပန်းတိုင်က သားသမီးရဲ့ အနာဂတ်ကို လုံခြုံအောင် လုပ်ဖို့ပါ — ပညာရေး ရန်ပုံငွေ၊ ကျန်းမာရေး ကာကွယ်မှု၊ အရေးပေါ် ငွေ။ ကလေးအတွက် နေ့တိုင်း $1 လောက် ပုံမှန် စုပေးတဲ့ Plan က ဒီရဲ့ အစိတ်အပိုင်းတစ်ခုပဲ — နှစ် ၁၀–၂၀ ကြာရင် ပညာရေး အတွက် အထောက်အကူ ကြီးကြီး ဖြစ်လာမယ်။",
              "ကလေးကို ငွေအကြောင်း သင်ပေးပါ — အသက် ၅–၆ နှစ် လောက်က စပြီး အိပ်ကပ် ငွေလေး ပေးတာ၊ စုဘူး သုံးတာ၊ 'ဒါ ဝယ်ချင်ရင် စောင့်ရမယ်' ဆိုတာ သင်ပေးတာက အကောင်းဆုံး အမွေပါ။ ငွေကို စီမံတတ်တဲ့ ကလေးက အရွယ်ရောက်ရင် ငွေကြောင့် ဒုက္ခ မရောက်ဘူး။",
              "မိသားစုအတွက် စာရွက်စာတမ်း ပြင်ထားပါ — အရေးပေါ် ဆက်သွယ်ရမယ့် သူ၊ အကောင့် စာရင်း၊ အရေးကြီး စာရွက်တွေ ဘယ်မှာရှိလဲ။ ဒါက စိတ်မကောင်းစရာ ကိစ္စပေမဲ့ မိသားစုကို အကာအကွယ်ပေးတဲ့ အလုပ်ပါ။"],
     "takeaway": "ကလေးအတွက် အကောင်းဆုံး အမွေက ငွေမဟုတ် — ငွေကို စီမံတတ်တဲ့ အသိပညာပါ။",
     "apply": "ကလေးအတွက် စုတဲ့ Plan ကို သူ အရွယ်ရောက်ရင် ရှင်းပြနိုင်အောင် မှတ်တမ်း ထားပါ — ဘယ်လို စုခဲ့လဲ၊ ဘာကြောင့် စုခဲ့လဲ။"},
]

# English translations of FIN_LESSONS (Tab 8, Wai asked 2026-12-02) —
# same order, same levels (basic/inter/adv), shown when Language = English.
# English translations of the 24 financial-literacy lessons (FIN_LESSONS)
# in Trading Master Pro. Same order, same keys, same level values
# ("basic" / "inter" / "adv") as the Burmese source. Generated 2026-12-02.

FIN_LESSONS_EN = [
    {"level": "basic", "title": "What Is Money?",
     "body": ["Money is a tool for exchanging goods — it has no value of its own; it is valuable because people accept it. Money has only three jobs: to buy things, to save, and to measure value.",
              "Having more money does not mean being rich — if your income is high but your spending is high too, nothing is left in your hands. Being rich means the gap between income and spending (the amount you can save).",
              "So the first thing to do is not to fear or hate money, but to understand it. Money is neither good nor bad — in skilled hands it is a tool, in unskilled hands it is a burden."],
     "takeaway": "Money is not the goal — it is a tool for gaining freedom.",
     "apply": "Start writing down this month's income and expenses — only once you know how much you can save can you make a plan."},
    {"level": "basic", "title": "Income and Expenses — Measure First",
     "body": ["The foundation of managing money is measuring it. You cannot fix anything without knowing how much comes in and how much goes out each month. Write down all income — salary, extra income, business income.",
              "Split expenses into categories — food, rent, transport, phone bills, fun. Only after recording a full month exactly can you see where the money is leaking. Small daily purchases usually add up to a lot in total.",
              "A piece of paper or your phone's Notes app is enough — you don't need a big app. What matters is recording the whole month, then looking back at it."],
     "takeaway": "If you don't measure it, you can't manage it — only once you know income and expenses can the other steps begin.",
     "apply": "Starting tomorrow, record one month — note each type of income separately."},
    {"level": "basic", "title": "How to Budget — The 50/30/20 Rule",
     "body": ["A budget is not about restricting yourself — it is about deciding in advance where your money will go. The easiest rule is 50/30/20 — 50% of income for needs (food, housing, transport), 30% for wants (fun spending), 20% for savings and paying off debt.",
              "In real life in Myanmar, food and rent often take more than 50% — that is fine, adjust the numbers to your own situation. What matters is not letting the savings part become 0% — start with even 5%.",
              "Review your budget every month. Going over in one month is not a problem — but if you go over in the same category three months in a row, you need to adjust that category."],
     "takeaway": "A budget means you tell your money what to do — not the other way round.",
     "apply": "Write a budget for this month — set aside 10% for savings first, then spend the rest."},
    {"level": "basic", "title": "Emergency Fund",
     "body": ["An emergency fund is money set aside for sudden costs — hospital, a broken motorbike, time off work. Without it, every emergency means taking on debt or selling an investment.",
              "The standard is 3–6 months of monthly expenses. Start with just one month's worth — if the target is too big, you will feel discouraged. Once you reach it, keep this money in a separate place you cannot easily touch.",
              "The most important rule — do not keep your emergency fund in a trading account. Trading money can be lost; emergency money must not be lost. Keep the two completely separate."],
     "takeaway": "An emergency fund is insurance — best when you never need it, most dangerous when you don't have it.",
     "apply": "Separate from your investment plan, start saving an emergency fund — start with just 50,000 Ks a month."},
    {"level": "basic", "title": "Debt — Good Debt, Bad Debt",
     "body": ["Not all debt is bad. Debt that increases your income (for example, buying a machine for your business) can be good debt. But high-interest debt taken for spending or fun is spending your future income in advance.",
              "Interest is the price of debt — borrowing at 20% interest means for every 100,000 Ks you borrow, you pay 20,000 Ks extra per year. The higher the interest, the heavier the debt. If you have a lot of debt, pay off the highest-interest one first (the avalanche method).",
              "Remember one rule — do not borrow without a certain income. If you take a loan, first calculate the amount you can repay each month, then borrow."],
     "takeaway": "Debt is a knife — useful when used in the right place, it cuts your own hand when used wrong.",
     "apply": "If you have debt, list it — find which one has the highest interest, and clear that one first."},
    {"level": "basic", "title": "Pay Yourself First",
     "body": ["Most people save whatever is left after spending — so by the end of the month there is nothing left to save. The right order is the reverse — on payday, set the savings aside first, and spend only what remains.",
              "The amount does not matter — even 1,000 Ks a day; what matters is the habit. Once the habit sticks, the amount will grow on its own. A plan that automatically saves about $1 a day works on this same principle.",
              "If you can, make it automatic — so the savings reach your savings account on payday by itself. Trusting a system is more reliable than trusting your own willpower."],
     "takeaway": "Saving is not what you do after spending — it is setting money aside on the day you get paid.",
     "apply": "Set a reminder to put savings aside on payday — or make it automatic, like a DCA plan."},
    {"level": "basic", "title": "How to Set Money Goals (SMART Goals)",
     "body": ["Saving without a goal is like walking with no destination — tiring, and you never know where you have arrived. A good goal is SMART — Specific, Measurable, Achievable, Relevant, Time-bound.",
              "For example — 'I will save money' is not a goal. 'I will save an emergency fund of 600,000 Ks within 6 months' is a goal. Only with a time and an amount can you measure progress.",
              "Split your goals into three levels — short (within 3 months), medium (1–3 years), long (5 years and more). A long goal like a child's education fund is the one to start earliest."],
     "takeaway": "If the goal is vague, saving will not last — only a goal with a time and an amount works.",
     "apply": "Write down 3 goals — one short, one medium, one long. Add the amount and the date."},
    {"level": "basic", "title": "Bank Accounts and How to Save Money",
     "body": ["Keeping money in a bank is safer than keeping it at home — it protects against theft, fire and floods. A savings account earns a little interest and is easy to withdraw from. A fixed deposit earns more interest, but you cannot withdraw until the set time.",
              "Split accounts by purpose — a daily-use account, an emergency fund account, a savings account. If they are mixed together, you no longer know which money is for what, and you end up spending it.",
              "One thing to watch — bank interest is often lower than inflation — meaning the buying power of money kept in a bank slowly falls. So keep only your emergency fund and short-term savings in a bank, and consider investing for the long term."],
     "takeaway": "A bank is a good place to keep money — but not a place to get rich.",
     "apply": "Check whether your trading money, emergency money and daily-use money are kept separate."},
    {"level": "inter", "title": "Inflation — Money Quietly Losing Value",
     "body": ["Inflation means prices rise and money's buying power falls. What you can buy today with 100,000 Ks, you will not be able to buy with the same 100,000 Ks in 5 years. If you keep money at home as it is, its value is quietly shrinking.",
              "That is why 'keeping it where it earns interest is safe' is only half true — if interest is 5% and inflation is 10%, the real return is −5%. For every money decision, subtract inflation first and then calculate.",
              "In Myanmar the kyat's value moves a lot — so holding only one kind of money (kyat alone) is itself a risk. Spreading it across gold, dollars and investments reduces the damage from inflation."],
     "takeaway": "The problem is not that money does not grow — the problem is that money loses value.",
     "apply": "Compare your savings interest rate with the inflation rate — is your real return positive?"},
    {"level": "inter", "title": "Compound Interest — Interest on Interest",
     "body": ["Compound interest means earning interest on interest — interest on the original money, and also on the interest already earned. It is slow in the first years, but over time it grows faster and faster — that is why starting earliest matters most.",
              "Remember the Rule of 72 — divide 72 by the interest rate and you know how many years it takes for money to double. At 10% interest it is 7.2 years; at 6% it is 12 years. How long it takes money to double depends on the interest rate.",
              "A plan that saves about $1 a day works on this same principle — the amount is small, but after 10–20 years of compounding, the difference becomes big. What matters is not the amount — it is time and doing it without stopping."],
     "takeaway": "Compound interest is time's friend — starting early always beats starting late.",
     "apply": "Don't stop a regular savings plan — a small amount of money combined with time becomes powerful."},
    {"level": "inter", "title": "Risk vs Return — There Is No Free Lunch",
     "body": ["The basic rule of the money world is: the higher the risk, the higher the return can be — but 'can be' is not a guarantee. A high-risk investment can earn a lot, but it can also lose a lot. If someone guarantees high returns with no risk, they are lying.",
              "Separate two kinds of risk — Risk Tolerance (how much you can bear emotionally) and Risk Capacity (how much you can bear financially). At 20 you can take more risk (you have time); at 60 you cannot.",
              "The same rules apply in trading — risk only 1%, R:R 1:2, one position at a time. These rules are the same in trading and in all investing."],
     "takeaway": "A high return is not always good — first ask what risk it comes with.",
     "apply": "For every investment you look at, first ask: 'What is the worst loss that could happen?'"},
    {"level": "inter", "title": "Diversification — Don't Put All Your Eggs in One Basket",
     "body": ["Diversification means splitting risk — if you hold only one stock, one crypto, or only gold, the moment that one falls, everything is hit. If you split across different types, while one is falling another can hold things up.",
              "There are two levels of splitting — by type (cash, stocks, gold, crypto) and within a type (different stocks, different cryptos). For example — a DCA plan split across different coins (BTC 50% / ETH 30% / SOL 20%) follows this same principle.",
              "But splitting too much is not good either — if you split across 20 things, you no longer know any of them well. Splitting across 4–8 things you understand, in amounts you can measure, is enough."],
     "takeaway": "Diversification does not make losses disappear — it makes losses bearable.",
     "apply": "List everything you own — check how much is concentrated in one place."},
    {"level": "inter", "title": "Stocks, Bonds, ETFs, Gold, Crypto — Asset Types",
     "body": ["A stock is owning part of a company — if the company grows, the price rises, and you can get dividends. A bond is a loan — you get interest, the risk is low, and so is the return. An ETF buys many stocks at once — an S&P 500 ETF owns all 500 big American companies at the same time.",
              "Gold is a store of value — its price rises slowly, but in a crisis its value does not vanish. Crypto is the newest and most volatile — it can earn a lot, but it can also fall by half.",
              "Every type has its place — what matters is not relying on one alone, but splitting according to your age, your goals and how much risk you can bear."],
     "takeaway": "Each asset is a different tool — you need to know which tool to use for which job.",
     "apply": "In Tab 2 you look at the S&P 500 and the gold price every day — those are parts of your portfolio. (SPCX is a SpaceX perpetual, not the S&P 500.)"},
    {"level": "inter", "title": "Tax Basics — Tax Eats Your Return",
     "body": ["Tax takes a part of your investment return. If you earn 20% and pay 10% tax, only 18% stays in your hand. That is why for every investment decision you should calculate the after-tax return.",
              "In Myanmar the capital gains tax system for individual investors is still not clear — but keeping records of buy price, sell price and date is always right. If the law changes, having records will make things easier.",
              "One rule — do not choose an investment to avoid tax. A good investment is not one with low tax — it is one with good returns and suitable risk."],
     "takeaway": "Tax is part of the return — never calculate a return without tax.",
     "apply": "Keep good records of trades and investments (a diary) — you will need them if tax questions come up."},
    {"level": "inter", "title": "Insurance — Protection Against Disaster",
     "body": ["Insurance is not an investment — it is protection. One hospital stay can cost tens of lakhs; insurance exists to cover that. Without insurance, such a cost could wipe out everything you have saved.",
              "The rule for buying insurance — insure only losses you cannot bear (a big hospital bill, losing a life). Don't spend money insuring small losses (a broken phone) — you can bear those yourself.",
              "Be careful with products that mix insurance and investment — the interest is low, the protection is incomplete, and you often lose on both sides."],
     "takeaway": "Insurance is not for getting rich — it is for protecting yourself from becoming poor.",
     "apply": "Think about where the money would come from if your family faced a hospital bill — if there is no answer, consider insurance."},
    {"level": "inter", "title": "Saving for the Future — A Retirement Plan",
     "body": ["Retirement is not something to think about only when you are old — it works only if you start early. Saving a little each month at 25 works better than saving a lot at 45 — because of compound interest.",
              "In Myanmar the pension system is weak — you cannot rely on a government pension. You have to save by yourself. The target is to have 10–15 years of monthly expenses by age 60.",
              "Most important is not a plan that relies on your children — only by preparing your own future yourself will you not become a burden on them."],
     "takeaway": "The best time to plan for retirement was 20 years ago — the second-best time is today.",
     "apply": "Like saving for your child, consider separate long-term savings for yourself too — start with just a small amount."},
    {"level": "adv", "title": "Asset Allocation — How to Split Your Money",
     "body": ["Asset allocation is the decision of how to split money between asset types — how much in stocks, how much in bonds/cash, how much in gold/crypto. This one decision alone determines about 80% of investment success.",
              "The easiest rule is 100 minus your age — at 30, 70% stocks and 30% bonds/cash. As you get older, reduce stocks and increase the safer part. This is only a starting point — adjust it to your risk tolerance and your goals.",
              "In real life in Myanmar there is almost no bond market — so the safe part has to be replaced with bank fixed deposits, gold and dollars. What matters is keeping the risky part, like stocks and crypto, as only a portion of your total."],
     "takeaway": "What you buy matters less than how you split it.",
     "apply": "Write down all your assets as percentages — stocks / crypto / gold / cash."},
    {"level": "adv", "title": "Rebalancing — Bringing Your Allocation Back in Line",
     "body": ["Rebalancing means bringing your allocation back to its original ratio. If stocks rise so 70% becomes 85%, sell a little stock and buy cash/gold. This automatically does 'sell what went up, buy what went down'.",
              "How often? Once or twice a year is enough. Rebalancing too often wastes time and causes confusion. Rebalance only when the allocation has drifted by more than 5%.",
              "Look at a DCA plan with the same eye — if you set BTC at 50% but BTC rises and it becomes 60%, consider checking the allocation once a year and rebalancing it."],
     "takeaway": "Rebalancing is a system that forces you to sell what went up and buy what went down.",
     "apply": "Note down that you will check your portfolio allocation once a year (for example, at the new year)."},
    {"level": "adv", "title": "Valuation Basics — P/E, PEG, P/B",
     "body": ["Valuation means checking whether a stock's price is fair. P/E is price ÷ earnings — the lower it is, the cheaper the price. Forward P/E is calculated with next year's earnings — if earnings are expected to grow, the forward P/E will be lower.",
              "PEG compares P/E with growth — a PEG below 1 means the price is cheap relative to growth. P/B is price ÷ book value — it checks whether the price is high compared with what the company owns.",
              "But don't look at one number alone — a stock with a low P/E may be cheap because the company is in trouble. Compare it with companies in the same business, and look at it together with growth. The pre-buy checklist in Tab 2 checks this automatically."],
     "takeaway": "Cheap does not always mean good value — first ask why it is cheap.",
     "apply": "In Tab 2, switch between NVDA and SNDK and compare their P/E and PEG."},
    {"level": "adv", "title": "Advanced DCA — When Does DCA Win?",
     "body": ["DCA works best in a market that moves up and down — when prices fall you get more, when prices rise you get less, and your average buying price becomes cheaper. In a market that only goes up, buying everything at once (lump sum) has historically earned more.",
              "But for most people DCA is better — for a psychological reason. If you buy a lump sum and the price falls, you get discouraged and sell. DCA protects you from that mistake.",
              "Value Averaging is an advanced version of DCA — you buy more when the price falls and less when it rises. But its rules are complicated — first do basic DCA for 1 year, then consider it."],
     "takeaway": "DCA is not the most profitable method — it is the method with the fewest mistakes.",
     "apply": "Keep doing DCA — remember that the months when prices fall are the best buying times."},
    {"level": "adv", "title": "Behavioral Finance — How Your Mind Steals Your Money",
     "body": ["People think they decide with reason, but in reality emotions and mistakes drive most decisions. Loss Aversion — the pain of losing $100 is twice as strong as the joy of gaining $100. That is why people hold losing trades for a long time and sell winning trades too early.",
              "Anchoring — being stuck on your buying price. 'I paid $200 when I bought it, I will sell only when it gets back to $200' is anchoring — the market does not care about your buying price. Herding — following what everyone else does, the root of FOMO.",
              "The protection is a system — written rules and automatic action (like DCA), using a checklist, writing a diary. You cannot trust your mind — trust the system. The psychology articles in Tab 4 are about exactly this."],
     "takeaway": "In the market, the biggest enemy is not the market — it is your own mind.",
     "apply": "Before every trade, always check Tab 4's Discipline Checklist — it is a net that catches mental mistakes."},
    {"level": "adv", "title": "Real Estate vs Financial Assets — A House vs an Investment",
     "body": ["Buying a house to live in is not the same as buying one to invest. A house to live in gives peace of mind, but it does not pay you money — it costs tax, repairs and maintenance. If it is an investment house, you have to calculate the rental return and the price rise.",
              "The weakness of real estate is liquidity — selling can take months, and you cannot sell it in parts. Stocks and ETFs can be sold in part, and you get the money within a day.",
              "In Myanmar land prices have historically risen — but that is not a reason to buy a house. Buying a house to live in is a life decision; buying one to invest is a money decision — don't mix the two."],
     "takeaway": "A house to live in is a life need — not something you buy under the name of investment.",
     "apply": "If you are thinking of buying a house, first calculate the rental return (one year's rent ÷ buying price)."},
    {"level": "adv", "title": "Side Income / Business — Lessons from an Extra-Income Business",
     "body": ["The purpose of side income is to add another income stream — if you rely on one salary alone, the moment it stops, everything stops. For example — a small business selling an online service, a little monthly income from each customer, a little profit — but when customers grow, it becomes a second salary.",
              "The rule for growing a business — first make the profitable model solid, then expand. When customers grow, the monthly profit can become a second salary. But if advertising costs keep rising while customers don't grow, stop and think again.",
              "Most important is keeping business money and personal money separate — if you spend all the sales money, nothing is left to grow the business. Put part of the profit back into the business (for example, to buy more stock) and use only part of it yourself."],
     "takeaway": "Side income is not a road to wealth — it is a road to reducing dependence on one salary.",
     "apply": "Keep a separate monthly profit/loss record for the extra-income business — check the customer count and profit every month."},
    {"level": "adv", "title": "Family Money Management — For the Children",
     "body": ["The main goal of family money is to make your children's future secure — an education fund, health protection, an emergency fund. A plan that regularly saves about $1 a day for a child is one part of this — after 10–20 years it becomes a big help for education.",
              "Teach your child about money — starting around age 5–6, giving a little pocket money, using a savings box, teaching 'if you want this, you have to wait' is the best inheritance. A child who knows how to manage money will not suffer because of money when grown up.",
              "Prepare documents for the family — who to contact in an emergency, a list of accounts, where the important papers are. It is an unpleasant subject, but it is work that protects the family."],
     "takeaway": "The best inheritance for a child is not money — it is the knowledge of how to manage money.",
     "apply": "Keep a record of the savings plan for your child, so you can explain it when they grow up — how you saved, and why you saved."},
]

# ==========================================
# TAB 3: Daily Setup — Price Action checklist scan (PA only,
# per Wai 2026-11-30: SMC removed so strategies stay separate).
# Signals + AI view. Wai first asked for no exact prices
# (2026-12-03), then on 2026-12-22 asked for a zone chart with
# real H4 candles: Entry / Target / Stop Loss zones with prices
# beside the chart. Zones are swing S/R reference areas only.
# Wai decides entry himself. Scans H4 + D1, scores each pair
# against the Tab 1 PA checklist, and writes a short article
# for the best 1-3 setups of the day.
# ==========================================
def swing_points(closed, left=2, right=2):
    """[(idx, 'H'/'L', price)] simple fractal swing highs/lows."""
    pts = []
    for i in range(left, len(closed) - right):
        h, l = closed[i][1], closed[i][2]
        if all(h >= closed[j][1] for j in range(i - left, i + right + 1) if j != i):
            pts.append((i, "H", h))
        if all(l <= closed[j][2] for j in range(i - left, i + right + 1) if j != i):
            pts.append((i, "L", l))
    return pts

def detect_bos(closed, recent=5):
    """'up'/'down' if the most recent swing high/low was broken by a close
    within the last `recent` candles, else None."""
    pts = swing_points(closed)
    sh = [p for p in pts if p[1] == "H"]
    sl = [p for p in pts if p[1] == "L"]
    if sh:
        idx, _, level = sh[-1]
        for k in range(idx + 1, min(len(closed), idx + 1 + recent)):
            if closed[k][3] > level and closed[k - 1][3] <= level:
                return "up"
    if sl:
        idx, _, level = sl[-1]
        for k in range(idx + 1, min(len(closed), idx + 1 + recent)):
            if closed[k][3] < level and closed[k - 1][3] >= level:
                return "down"
    return None

def detect_sweep(closed, recent=5):
    """'up' = swept below a recent swing low then closed back above it
    (bullish sweep); 'down' = swept above a swing high then closed back
    below it. Checks only the last `recent` candles."""
    pts = swing_points(closed)
    seg = closed[-recent:]
    sl = [p for p in pts if p[1] == "L"]
    sh = [p for p in pts if p[1] == "H"]
    if sl:
        level = sl[-1][2]
        for k in seg:
            if k[2] < level and k[3] > level:
                return "up"
    if sh:
        level = sh[-1][2]
        for k in seg:
            if k[1] > level and k[3] < level:
                return "down"
    return None

def detect_fvg(closed, lookback=12):
    """Nearest unfilled fair value gap: ('bull', zone_low, zone_high) or
    ('bear', zone_low, zone_high), or None."""
    seg = closed[-lookback:]
    for i in range(len(seg) - 1, 1, -1):
        if seg[i][2] > seg[i - 2][1]:  # bullish gap
            lo, hi = seg[i - 2][1], seg[i][2]
            if closed[-1][3] > hi:
                return ("bull", lo, hi)
        if seg[i][1] < seg[i - 2][2]:  # bearish gap
            lo, hi = seg[i][1], seg[i - 2][2]
            if closed[-1][3] < lo:
                return ("bear", lo, hi)
    return None

def detect_ob(closed, lookback=20):
    """Last strong impulse candle's preceding opposite candle -> order block.
    Returns ('bull', low, high) or ('bear', low, high), or None."""
    seg = closed[-lookback:]
    bodies = sorted(abs(k[3] - k[0]) for k in seg)
    med = bodies[len(bodies) // 2] or 1e-9
    for i in range(len(seg) - 1, 0, -1):
        o, h, l, c = seg[i][:4]
        if abs(c - o) >= 2 * med:
            po, ph, pl, pc = seg[i - 1][:4]
            if c > o and pc < po:
                return ("bull", pl, ph)
            if c < o and pc > po:
                return ("bear", pl, ph)
    return None

def near_lows_highs(closed, window=10):
    """(near_lows, near_highs) for the last closed candle vs the last
    `window` closed candles (2% band, same rule as the hourly watch)."""
    seg = closed[-window:]
    lo10 = min(k[2] for k in seg)
    hi10 = max(k[1] for k in seg)
    last = closed[-1]
    return (last[2] <= lo10 * 1.02, last[1] >= hi10 * 0.98)

def h4_volume_warning(c4h, direction):
    """H4 Volume/VSA warning only — never changes the PA checklist score.

    Backtested 2026-12-05: Absorption/Climax were the weak categories, while
    Strong volume was not reliable as a hard filter. Reference volume/range
    use the prior 20 H4 candles from the same time slot. Forex has no
    reliable volume in this app, so it returns None.
    Returns {'type': 'Absorption'|'Climax', 'volume_ratio': x,
    'range_ratio': y} or None."""
    if direction not in ("Long", "Short") or len(c4h) < 30:
        return None
    cur = c4h[-1]
    if len(cur) < 6 or cur[5] is None:
        return None
    refs = [k for k in c4h[:-1]
            if len(k) >= 6 and k[5] is not None
            and (cur[4] - k[4]) % 86400000 == 0][-20:]
    if len(refs) < 20:
        return None
    med_vol = median(k[5] for k in refs)
    med_range = median(k[1] - k[2] for k in refs)
    o, h, l, c = cur[:4]
    rng = h - l
    if med_vol <= 0 or med_range <= 0 or rng <= 0:
        return None
    volume_ratio = cur[5] / med_vol
    range_ratio = rng / med_range
    close_pos = (c - l) / rng
    upper_ratio = (h - max(o, c)) / rng
    lower_ratio = (min(o, c) - l) / rng
    near_low, near_high = near_lows_highs(c4h)
    if direction == "Long":
        absorption = volume_ratio >= 1.8 and upper_ratio >= 0.35 and close_pos <= 0.55
        climax = volume_ratio >= 2.5 and range_ratio >= 1.8 and near_high
    else:
        absorption = volume_ratio >= 1.8 and lower_ratio >= 0.35 and close_pos >= 0.45
        climax = volume_ratio >= 2.5 and range_ratio >= 1.8 and near_low
    if absorption:
        return {"type": "Absorption", "volume_ratio": volume_ratio,
                "range_ratio": range_ratio}
    if climax:
        return {"type": "Climax", "volume_ratio": volume_ratio,
                "range_ratio": range_ratio}
    return None

def analyze_setup_from(c1d, c4h, pair):
    """PA-only (7) checklist scan from already-closed D1 + H4 candle lists.
    Same logic Tab 3 uses live — the backtest reuses it on historical slices.
    Returns a dict, or None if data is too short."""
    if len(c1d) < 60 or len(c4h) < 60:
        return None
    # Reference price = latest CLOSED H4 close (at most 4h old). The D1 close
    # can be up to 24h stale and made SL/TP distances (and R:R) misleading.
    price = c4h[-1][3]
    ma_d1 = sma([k[3] for k in c1d], 200)
    ma_h4 = sma([k[3] for k in c4h], 200)
    ma_d1_prev = sma([k[3] for k in c1d[:-10]], 200)
    # Short-history pairs (e.g. SNDK) have no MA200 yet — fall back to trend.
    d1_up = (price > ma_d1) if ma_d1 is not None else (price > c1d[-20][3])
    h4_up = (price > ma_h4) if ma_h4 is not None else (price > c4h[-20][3])
    slope_up = (ma_d1 >= ma_d1_prev) if (ma_d1 is not None and ma_d1_prev is not None) else d1_up
    pat4h = detect_patterns(c4h)
    pat1d = detect_patterns(c1d)
    bull_pat = [p for p in pat4h + pat1d if p in ("Hammer", "Bullish Engulfing")]
    bear_pat = [p for p in pat4h + pat1d if p in ("Shooting Star", "Bearish Engulfing")]
    nl4h, nh4h = near_lows_highs(c4h)
    nl1d, nh1d = near_lows_highs(c1d)
    dist_d1 = (price / ma_d1 - 1) * 100 if ma_d1 is not None else None
    # Bigger swings (5,5) for TP1/SL levels — small (2,2) fractals sit too
    # close to price and make R:R meaningless.
    pts_big = swing_points(c1d, left=5, right=5)
    hi_big = [p[2] for p in pts_big if p[1] == "H"]
    lo_big = [p[2] for p in pts_big if p[1] == "L"]
    # --- direction votes ---
    votes = 0
    votes += 1 if d1_up else -1
    votes += 1 if h4_up else -1
    votes += len(bull_pat) - len(bear_pat)
    direction = "Long" if votes >= 2 else ("Short" if votes <= -2 else "Neutral")
    is_long = direction == "Long"
    is_short = direction == "Short"
    # --- PA checklist (7) ---
    pa = []
    pa.append((t("D1 Trend ရှင်းတယ် (MA200 + Slope တူ)", "D1 trend clear (MA200 + slope agree)"),
               (d1_up and slope_up) or ((not d1_up) and (not slope_up)),
               t(f"ဈေး {'အပေါ်' if d1_up else 'အောက်'} MA200, Slope {'အတက်' if slope_up else 'အကျ'}" if ma_d1 is not None else "MA200 မရှိ — 20-candle Trend နဲ့ စစ်ထားတယ်",
                 f"Price {'above' if d1_up else 'below'} MA200, slope {'up' if slope_up else 'down'}" if ma_d1 is not None else "No MA200 yet — checked with 20-candle trend")))
    pa.append((t("H4 + D1 Align ဖြစ်တယ်", "H4 aligns with D1"),
               d1_up == h4_up,
               t("နှစ်ခုလုံး MA200 ရဲ့ " + ("အပေါ်" if d1_up else "အောက်"),
                 "Both " + ("above" if d1_up else "below") + " MA200")))
    pat_names = ", ".join(pat4h + pat1d) if (pat4h or pat1d) else t("မရှိ", "none")
    pat_ok = (is_long and bull_pat and not bear_pat) or (is_short and bear_pat and not bull_pat)
    pa.append((t("Candle Pattern — Trend ဘက်မှာ", "Candle pattern in trend direction"),
               bool(pat_ok),
               t(f"H4: {', '.join(pat4h) if pat4h else '—'} · D1: {', '.join(pat1d) if pat1d else '—'}",
                 f"H4: {', '.join(pat4h) if pat4h else '—'} · D1: {', '.join(pat1d) if pat1d else '—'}")))
    loc_ok = (is_long and (nl4h or nl1d)) or (is_short and (nh4h or nh1d))
    pa.append((t("Pattern နေရာ ကောင်းတယ် (Low/High နား)", "Pattern location good (near low/high)"),
               bool(loc_ok),
               t("H4: " + ("Low နား" if nl4h else ("High နား" if nh4h else "အလယ်")) + " · D1: " + ("Low နား" if nl1d else ("High နား" if nh1d else "အလယ်")),
                 "H4: " + ("near low" if nl4h else ("near high" if nh4h else "middle")) + " · D1: " + ("near low" if nl1d else ("near high" if nh1d else "middle")))))
    pa.append((t("TF ချင်း Conflict မရှိ", "No conflict between timeframes"),
               not (bull_pat and bear_pat),
               t("Bullish + Bearish Pattern နှစ်ခုလုံး ပေါ်နေလား" if (bull_pat and bear_pat) else "Conflict မရှိ",
                 "Both bullish and bearish patterns showing" if (bull_pat and bear_pat) else "No conflict")))
    pa.append((t("MA200 နဲ့ အရမ်းမဝေးဘူး (Overextend မဖြစ်)", "Not overextended from MA200"),
               bool(dist_d1 is not None and abs(dist_d1) <= 15),
               t(f"MA200 နဲ့ {dist_d1:+.1f}% ကွာနေတယ်" if dist_d1 is not None else "MA200 data မလုံလောက် (သမိုင်း တိုသေးတယ်)",
                 f"{dist_d1:+.1f}% from MA200" if dist_d1 is not None else "Not enough MA200 data (short history)")))
    last_d1_green = c1d[-1][3] > c1d[-1][0]
    pa.append((t("နောက်ဆုံး D1 Candle — Trend ဘက်ကို ပိတ်တယ်", "Last D1 candle closed in trend direction"),
               (is_long and last_d1_green) or (is_short and not last_d1_green),
               t("D1 အစိမ်း" if last_d1_green else "D1 အနီ", "D1 green" if last_d1_green else "D1 red")))
    pa_score = sum(1 for _, ok, _ in pa if ok)
    # D1 trend bias (MA200 + slope) — used for the counter-trend warning in
    # Tab 3 and the Long/Short split in Tab 7 (Wai asked 2026-12-02).
    d1_bias = "Up" if (d1_up and slope_up) else ("Down" if ((not d1_up) and (not slope_up)) else "Mixed")
    # --- SL / TP1 refs ---
    sl_ref, tp_ref = None, None
    if is_long or is_short:
        levels = []
        if is_long:
            if any(p in ("Hammer", "Bullish Engulfing") for p in pat4h):
                levels.append(c4h[-1][2])
            if any(p in ("Hammer", "Bullish Engulfing") for p in pat1d):
                levels.append(c1d[-1][2])
            levels = [x for x in levels if x < price]
            if levels:
                sl_ref = max(levels)  # nearest invalidation below price
            else:
                lo_below = [l for l in lo_big if l < price]
                sl_ref = max(lo_below) if lo_below else None  # nearest swing low below
            above = [h for h in hi_big if h > price]
            tp_ref = min(above) if above else None
        else:
            if any(p in ("Shooting Star", "Bearish Engulfing") for p in pat4h):
                levels.append(c4h[-1][1])
            if any(p in ("Shooting Star", "Bearish Engulfing") for p in pat1d):
                levels.append(c1d[-1][1])
            levels = [x for x in levels if x > price]
            if levels:
                sl_ref = min(levels)  # nearest invalidation above price
            else:
                hi_above = [h for h in hi_big if h > price]
                sl_ref = min(hi_above) if hi_above else None  # nearest swing high above
            below = [l for l in lo_big if l < price]
            tp_ref = max(below) if below else None
    rr = None
    if sl_ref and tp_ref:
        rr = abs(tp_ref - price) / abs(price - sl_ref) if price != sl_ref else None
    return {"pair": pair, "price": price, "direction": direction, "votes": votes,
            "d1_up": d1_up, "h4_up": h4_up, "d1_bias": d1_bias,
            "pa": pa, "pa_score": pa_score, "pat_names": pat_names,
            "ma_d1": ma_d1, "ma_h4": ma_h4, "dist_d1": dist_d1,
            "volume_warning": h4_volume_warning(c4h, direction),
            "sl_ref": sl_ref, "tp_ref": tp_ref, "rr": rr,
            # Real closed H4 candles for the Daily Setup zone chart
            # (Wai asked 2026-12-22: candles must be the actual ones).
            "candles_h4": [tuple(k[:4]) for k in c4h[-42:]]}


@st.cache_data(ttl=1800)
def analyze_pair_setup(pair):
    """PA-only (7) checklist scan for one pair on D1 + H4.
    Returns a dict, or None if data is missing."""
    k1d = get_pair_klines(pair, "1d", 250)
    k4h = get_pair_klines(pair, "4h", 250)
    if not k1d or not k4h:
        return None
    return analyze_setup_from(closed_candles(k1d), closed_candles(k4h), pair)

def _setup_zones(r):
    """(entry, stop_loss, target) price zones from swing S/R refs.
    Long: entry at support, SL below it, target at resistance.
    Short: entry at resistance, SL above it, target at support.
    Returns None when the swing refs are missing."""
    sl, tp = r.get("sl_ref"), r.get("tp_ref")
    if not sl or not tp:
        return None
    if r["direction"] == "Long":
        return ((sl, sl * 1.003), (sl * 0.996, sl), (tp * 0.997, tp))
    if r["direction"] == "Short":
        # sl_ref = swing high (resistance) above, tp_ref = swing low below.
        return ((sl * 0.997, sl), (sl, sl * 1.004), (tp, tp * 1.003))
    return None

def _setup_zone_chart_svg(r, live_price):
    """Daily Setup Trade Plan chart (Wai approved 2026-12-22):
    real closed H4 candles, Entry / Stop Loss zones as bands with
    labels on the left, TP1/TP2 lines, status pill, and dashed
    projected paths A (plan) / B (plan invalid) starting at the
    last candle, with an H4 confirmation marker where they split.
    Zones are swing S/R reference areas, not entry advice."""
    candles = (r.get("candles_h4") or [])[-36:]
    zones = _setup_zones(r)
    if len(candles) < 5 or not zones:
        return None
    entry, stop, target = zones
    price = live_price or r["price"]
    is_long = r["direction"] == "Long"
    entry_mid = (entry[0] + entry[1]) / 2
    tp2 = (target[0] + target[1]) / 2
    tp1 = entry_mid + (tp2 - entry_mid) / 2
    sl_far = stop[0] if is_long else stop[1]
    span = abs(tp2 - entry_mid) or entry_mid * 0.01
    sgn = 1 if is_long else -1
    lo = min([c[2] for c in candles] + [entry[0], stop[0], target[0], tp1, price])
    hi = max([c[1] for c in candles] + [entry[1], stop[1], target[1], tp1, price])
    # Room above/below for path B.
    if is_long:
        lo = min(lo, sl_far - span * 0.12)
    else:
        hi = max(hi, sl_far + span * 0.12)
    pad = (hi - lo) * 0.04 or hi * 0.01
    lo, hi = lo - pad, hi + pad
    W, H, x0, x1, y0, y1 = 760, 440, 118, 500, 54, 400
    def Y(p):
        return y1 - (p - lo) / (hi - lo) * (y1 - y0)
    fmt = smc_fmt_price
    if entry[0] <= price <= entry[1]:
        status, scol = "Status: In Entry Zone - wait H4 confirmation", "#26a69a"
    elif (is_long and price < stop[0]) or (not is_long and price > stop[1]):
        status, scol = "Status: Plan Invalid - price beyond Stop Loss Zone", "#ef5350"
    else:
        away = (entry_mid - price) / price * 100
        status = f"Status: Waiting Retest - Entry {away:+.1f}% away"
        scol = "#ffca28"
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
         f'width="100%" role="img">'
         f'<rect x="0" y="0" width="{W}" height="{H}" rx="10" fill="#0e1117"/>']
    s.append(f'<text x="12" y="24" fill="#e6edf3" font-size="16" '
             f'font-weight="bold" font-family="sans-serif">'
             f'{r["pair"]} · {r["direction"]} · H4 · Trade Plan</text>')
    s.append(f'<rect x="12" y="32" width="430" height="20" rx="10" '
             f'fill="{scol}" fill-opacity="0.18"/>')
    s.append(f'<text x="22" y="46" fill="{scol}" font-size="12" '
             f'font-weight="bold" font-family="sans-serif">{status}</text>')
    # Entry / Stop Loss zones as bands across the chart.
    for (zlo, zhi), col in [(stop, "#ef5350"), (entry, "#ffca28")]:
        s.append(f'<rect x="{x0}" y="{Y(zhi):.1f}" width="{W - 12 - x0}" '
                 f'height="{max(Y(zlo) - Y(zhi), 3):.1f}" fill="{col}" '
                 f'fill-opacity="0.30"/>')
    step = (x1 - x0) / len(candles)
    bw = max(step * 0.62, 2.5)
    for i, (o, h, l, c) in enumerate(candles):
        col = "#26a69a" if c >= o else "#ef5350"
        cx = x0 + step * (i + 0.5)
        s.append(f'<line x1="{cx:.1f}" y1="{Y(h):.1f}" x2="{cx:.1f}" '
                 f'y2="{Y(l):.1f}" stroke="{col}" stroke-width="1.4"/>')
        top, bot = Y(max(o, c)), Y(min(o, c))
        s.append(f'<rect x="{cx - bw / 2:.1f}" y="{top:.1f}" width="{bw:.1f}" '
                 f'height="{max(bot - top, 1.6):.1f}" fill="{col}"/>')
    # Level lines + left-hand labels.
    labels = [(sl_far, "#ef5350", "Stop Loss Zone",
               f"{fmt(stop[0])} - {fmt(stop[1])}", -22 if not is_long else 22),
              (entry_mid, "#ffca28", "Entry Zone",
               f"{fmt(entry[0])} - {fmt(entry[1])}", 22 if not is_long else -22),
              (price, "#42a5f5", "Live Price", fmt(price), -18),
              (tp1, "#26a69a", "TP1", fmt(tp1), 18),
              (tp2, "#26a69a", "TP2 Target", fmt(tp2), 0)]
    label_ys = []
    for p, col, lab, sub, dy in labels:
        dash = ' stroke-dasharray="7 5"' if lab in ("Live Price", "TP1") else ""
        s.append(f'<line x1="{x0}" y1="{Y(p):.1f}" x2="{W - 12}" y2="{Y(p):.1f}" '
                 f'stroke="{col}" stroke-width="1.6" stroke-opacity="0.55"{dash}/>')
        ly = min(max(Y(p) + dy, y0 + 14), y1 - 14)
        for prev in label_ys:
            if abs(ly - prev) < 34:
                ly = prev + 34 if ly >= prev else prev - 34
        label_ys.append(ly)
        s.append(f'<text x="10" y="{ly - 3:.1f}" fill="{col}" font-size="13" '
                 f'font-weight="bold" font-family="sans-serif">{lab}</text>')
        s.append(f'<text x="10" y="{ly + 14:.1f}" fill="{col}" font-size="11" '
                 f'font-weight="bold" font-family="sans-serif">{sub}</text>')
    # Projected paths starting at the last candle.
    px = x1 + 4
    a_levels = [price,
                entry_mid - sgn * span * 0.02,
                entry_mid - sgn * span * 0.08,
                entry_mid,
                tp1 - sgn * span * 0.04,
                tp1 - sgn * span * 0.10,
                tp2 - sgn * span * 0.02]
    a_xs = [0, 45, 75, 110, 150, 185, 228]
    red = [(px + dx, Y(p)) for dx, p in zip(a_xs, a_levels)]
    b_levels = [entry_mid,
                sl_far - sgn * span * 0.06,
                sl_far - sgn * span * 0.01,
                sl_far - sgn * span * 0.11]
    yel = [(px + dx, Y(p)) for dx, p in zip([110, 145, 175, 228], b_levels)]
    for pts, col in [(red, "#ef5350" if not is_long else "#26a69a"),
                     (yel, "#ffeb3b")]:
        d = " ".join(f"{a:.0f},{b:.0f}" for a, b in pts)
        s.append(f'<polyline points="{d}" fill="none" stroke="{col}" '
                 f'stroke-width="3.5" stroke-dasharray="9 6" '
                 f'stroke-linejoin="round" stroke-linecap="round"/>')
    cxp, cyp = red[3]
    s.append(f'<circle cx="{cxp:.0f}" cy="{cyp:.0f}" r="6" fill="#0e1117" '
             f'stroke="#e6edf3" stroke-width="2.5"/>')
    s.append(f'<text x="{cxp - 28:.0f}" y="{cyp - 14:.0f}" fill="#e6edf3" '
             f'font-size="11" font-weight="bold" '
             f'font-family="sans-serif">H4 Confirm?</text>')
    acol = "#ef5350" if not is_long else "#26a69a"
    s.append(f'<text x="{red[-1][0] - 18:.0f}" y="{red[-1][1] - 8:.0f}" '
             f'fill="{acol}" font-size="13" font-weight="bold" '
             f'font-family="sans-serif">A</text>')
    s.append(f'<text x="{yel[-1][0] - 16:.0f}" y="{yel[-1][1] + 16:.0f}" '
             f'fill="#ffeb3b" font-size="13" font-weight="bold" '
             f'font-family="sans-serif">B</text>')
    risk = abs(entry_mid - sl_far)
    rr = span / risk if risk else 0
    s.append(f'<text x="12" y="{H - 12}" fill="#8b949e" font-size="12" '
             f'font-family="sans-serif">R:R to TP2 = 1 : {rr:.1f} · '
             f'Path A = plan · Path B = plan invalid</text>')
    s.append("</svg>")
    return "".join(s)

def _checklist_rows(items):
    """Checklist items -> dataframe with ✅/❌."""
    return pd.DataFrame(
        [{"✓ / ✗": "✅" if ok else "❌", t("စစ်ဆေးချက်", "Check"): label, t("တွေ့ရှိချက်", "Finding"): note}
         for label, ok, note in items])

# ==========================================
# SMC Setup (H1 bias + order block, M15 sweep/MSS status)
# Wai asked 2026-12-18 to show SMC setups in the app.
# Same mechanical rules as the 2026-12-17 H1/M15 backtest:
# - H1 swings: 2-candle fractal each side, confirmed 2 candles later.
# - H1 bias: bullish after H1 close breaks the last swing high (BOS up),
#   bearish after close below the last swing low (BOS down).
# - Order block: last opposite-close H1 candle before the impulse that
#   produced the BOS (search back <=20 candles); zone = its low..high.
#   One zone per bias leg; invalid if H1 closes beyond the far side.
# - M15 status: price returns into zone -> liquidity sweep (wick beyond
#   recent M15 swing, close back inside) within 48 M15 candles ->
#   MSS (M15 close beyond minor swing) within 16 candles after sweep.
# Display only: bias, zone and status in words. NO Entry/SL/TP prices
# (Wai's standing rule since 2026-12-03).
# ==========================================
def smc_swings(candles):
    """[(center_idx, confirm_idx, price, 'high'/'low')] 2-candle fractals."""
    out = []
    for i in range(2, len(candles) - 2):
        h, l = candles[i]["h"], candles[i]["l"]
        if all(h > candles[j]["h"] for j in (i - 2, i - 1, i + 1, i + 2)):
            out.append((i, i + 2, h, "high"))
        if all(l < candles[j]["l"] for j in (i - 2, i - 1, i + 1, i + 2)):
            out.append((i, i + 2, l, "low"))
    return out

def smc_h1_state(h1):
    """Final H1 state from closed H1 candles.
    Returns dict: bias 'long'/'short'/None, zlo, zhi, zone_time (ms when
    the zone became known), invalidated (bool)."""
    sw_by_confirm = {}
    for center, confirm, price, kind in smc_swings(h1):
        sw_by_confirm.setdefault(confirm, []).append((price, kind))
    bias = None
    zone = None  # (zlo, zhi, zone_time)
    invalidated = False
    last_sh = last_sl = None
    for i, c in enumerate(h1):
        bos = None
        if last_sh is not None and c["c"] > last_sh and bias != "long":
            bos = "long"
        elif last_sl is not None and c["c"] < last_sl and bias != "short":
            bos = "short"
        if bos:
            j = i
            if bos == "long":
                while j > 0 and h1[j]["c"] > h1[j]["o"] and h1[j - 1]["c"] < h1[j]["c"]:
                    j -= 1
                ob = None
                for k in range(j - 1, max(-1, j - 21), -1):
                    if h1[k]["c"] < h1[k]["o"]:
                        ob = h1[k]
                        break
            else:
                while j > 0 and h1[j]["c"] < h1[j]["o"] and h1[j - 1]["c"] > h1[j]["c"]:
                    j -= 1
                ob = None
                for k in range(j - 1, max(-1, j - 21), -1):
                    if h1[k]["c"] > h1[k]["o"]:
                        ob = h1[k]
                        break
            bias = bos
            invalidated = False
            zone = (ob["l"], ob["h"], c["t"] + 3600000) if ob else None
        elif zone is not None:
            zlo, zhi, _zt = zone
            if (bias == "long" and c["c"] < zlo) or (bias == "short" and c["c"] > zhi):
                zone = None
                invalidated = True
        for price, kind in sw_by_confirm.get(i, []):
            if kind == "high":
                last_sh = price
            else:
                last_sl = price
    return {"bias": bias,
            "zlo": zone[0] if zone else None,
            "zhi": zone[1] if zone else None,
            "zone_time": zone[2] if zone else None,
            "invalidated": invalidated}

def smc_status_from(h1, m15):
    """SMC status from closed H1 + M15 candle dicts (t=open ms).
    Returns dict with bias/zone/price/distance/status code, or None
    if data is too short. Status codes: no_bias, no_zone, zone_old,
    wait_zone, in_zone, touched, sweep_done, mss_ready, mss_done,
    expired, invalidated."""
    if len(h1) < 60 or len(m15) < 60:
        return None
    st_h1 = smc_h1_state(h1)
    bias, zlo, zhi = st_h1["bias"], st_h1["zlo"], st_h1["zhi"]
    price = m15[-1]["c"]
    out = {"bias": bias, "zlo": zlo, "zhi": zhi, "price": price,
           "dist_pct": None, "dist_side": None, "status": "no_bias",
           "sweep_ago": None, "mss_ago": None,
           "zone_age_h": None}
    if bias is None:
        return out
    if zlo is None:
        out["status"] = "invalidated" if st_h1["invalidated"] else "no_zone"
        return out
    out["zone_age_h"] = (m15[-1]["t"] - st_h1["zone_time"]) / 3600000
    if zlo <= price <= zhi:
        out["dist_pct"], out["dist_side"] = 0.0, "in"
    elif price > zhi:
        out["dist_pct"], out["dist_side"] = (price - zhi) / price * 100, "above"
    else:
        out["dist_pct"], out["dist_side"] = (zlo - price) / price * 100, "below"
    if st_h1["zone_time"] < m15[0]["t"]:
        out["status"] = "zone_old"
        return out
    # M15 state machine, same sequence/windows as the backtest.
    import bisect as _bisect
    sw = smc_swings(m15)
    highs = [(ci, cf, p) for ci, cf, p, k in sw if k == "high"]
    lows = [(ci, cf, p) for ci, cf, p, k in sw if k == "low"]
    conf = {id(highs): [cf for _, cf, _ in highs],
            id(lows): [cf for _, cf, _ in lows]}
    def recent_swing(lst, idx, min_center):
        j = _bisect.bisect_left(conf[id(lst)], idx) - 1
        while j >= 0 and lst[j][0] < min_center:
            j -= 1
        return (lst[j][0], lst[j][2]) if j >= 0 else None
    state = "wait_zone"
    touch_idx = sweep_idx = mss_idx = None
    for i, c in enumerate(m15):
        if c["t"] < st_h1["zone_time"]:
            continue
        if state in ("mss_done", "expired", "invalidated"):
            break
        if (bias == "long" and c["c"] < zlo) or (bias == "short" and c["c"] > zhi):
            state = "invalidated"
            break
        if state == "wait_zone":
            if c["l"] <= zhi and c["h"] >= zlo:
                state, touch_idx = "wait_sweep", i
            else:
                continue
        if state == "wait_sweep":
            if i - touch_idx > 48:
                state = "expired"
                break
            if bias == "long":
                ref = recent_swing(lows, i, touch_idx - 96)
                if ref and c["l"] < ref[1] and c["c"] > ref[1] and c["l"] <= zhi:
                    sweep_idx, state = i, "wait_mss"
            else:
                ref = recent_swing(highs, i, touch_idx - 96)
                if ref and c["h"] > ref[1] and c["c"] < ref[1] and c["h"] >= zlo:
                    sweep_idx, state = i, "wait_mss"
            continue
        if state == "wait_mss":
            if i - sweep_idx > 16:
                state = "expired"
                break
            if i == sweep_idx:
                continue
            if bias == "long":
                ref = recent_swing(highs, i, touch_idx - 16)
                if ref and c["c"] > ref[1]:
                    mss_idx, state = i, "mss_done"
            else:
                ref = recent_swing(lows, i, touch_idx - 16)
                if ref and c["c"] < ref[1]:
                    mss_idx, state = i, "mss_done"
    last_i = len(m15) - 1
    if sweep_idx is not None:
        out["sweep_ago"] = last_i - sweep_idx
    if mss_idx is not None:
        out["mss_ago"] = last_i - mss_idx
    if state == "wait_zone":
        out["status"] = "wait_zone"
    elif state == "wait_sweep":
        out["status"] = "in_zone" if out["dist_side"] == "in" else "touched"
    elif state == "wait_mss":
        out["status"] = "sweep_done"
    elif state == "mss_done":
        # MSS only counts as "ready" while it is still fresh (<=16 M15).
        out["status"] = "mss_ready" if out["mss_ago"] is not None and out["mss_ago"] <= 16 else "mss_done"
    else:
        out["status"] = state  # expired / invalidated
    return out

@st.cache_data(ttl=300)
def fetch_smc_klines(symbol, interval, limit):
    """Futures klines -> list of candle dicts (closed only) or None.
    www.binance.com first (fapi host returns 451 from some networks)."""
    step_ms = {"1h": 3600000, "15m": 900000}[interval]
    for base in ("https://www.binance.com", "https://fapi.binance.com",
                 "https://data-api.binance.vision"):
        try:
            r = requests.get(f"{base}/fapi/v1/klines",
                             params={"symbol": symbol, "interval": interval,
                                     "limit": limit}, timeout=10)
            data = r.json()
            if isinstance(data, list) and len(data) > 5:
                now_ms = int(datetime.now(ZoneInfo("UTC")).timestamp() * 1000)
                return [{"t": int(k[0]), "o": float(k[1]), "h": float(k[2]),
                         "l": float(k[3]), "c": float(k[4])}
                        for k in data if int(k[0]) + step_ms <= now_ms]
        except Exception:
            continue
    return None

@st.cache_data(ttl=300)
def analyze_smc_pair(pair):
    """Live SMC status for one pair, or {'pair': pair, 'error': True}."""
    h1 = fetch_smc_klines(pair, "1h", 400)
    m15 = fetch_smc_klines(pair, "15m", 1500)
    if not h1 or not m15:
        return {"pair": pair, "error": True}
    res = smc_status_from(h1, m15)
    if res is None:
        return {"pair": pair, "error": True}
    res["pair"] = pair
    res["error"] = False
    return res

def smc_fmt_price(v):
    if v is None:
        return "—"
    if v >= 1000:
        return f"{v:,.1f}"
    if v >= 10:
        return f"{v:,.2f}"
    if v >= 0.1:
        return f"{v:,.4f}"
    return f"{v:,.6f}"

def smc_status_text(r):
    """Bilingual M15 status in words only — never Entry/SL/TP prices."""
    s = r.get("status")
    if s == "mss_ready":
        return t("✅ MSS confirm — Setup Ready", "✅ MSS confirmed — setup ready")
    if s == "sweep_done":
        return t("🟡 Sweep ဖြစ်ပြီးပြီ — MSS စောင့်နေတယ်", "🟡 Sweep done — waiting for MSS")
    if s == "in_zone":
        return t("🟡 Zone ထဲ ရောက်နေပြီ — Sweep စောင့်နေတယ်", "🟡 Price in zone — waiting for sweep")
    if s == "touched":
        return t("🟡 Zone ထိပြီးပြီ — Sweep စောင့်နေတယ်", "🟡 Zone touched — waiting for sweep")
    if s == "wait_zone":
        return t("⏳ Zone ထဲ ပြန်လာဖို့ စောင့်နေတယ်", "⏳ Waiting for price to return to zone")
    if s == "mss_done":
        return t("✔️ MSS ဖြစ်ပြီးသား — နောက် Zone စောင့်ပါ", "✔️ MSS already happened — wait for next zone")
    if s == "expired":
        return t("⌛ အချိန်ကျော်သွားပြီ — နောက် Zone စောင့်ပါ", "⌛ Setup expired — wait for next zone")
    if s == "invalidated":
        return t("❌ Zone ပျက်သွားပြီ", "❌ Zone invalidated")
    if s == "zone_old":
        return t("⌛ Zone ကြာနေပြီ — အခြေအနေ အတည်မပြုနိုင်", "⌛ Zone is old — status cannot be confirmed")
    if s == "no_zone":
        return t("— Order Block Zone မရှိ", "— No order block zone")
    return t("➖ Bias မရှင်း (Neutral)", "➖ No clear bias (neutral)")


# ==========================================
# CRT Setup (H1 range/sweep, 15m MSS status)
# Wai asked 2026-12-27 to test CRT himself in the app.
# Rules: last closed H1 pair - Candle1 range, Candle2 sweeps one
# side only and closes back inside. Then 15m MSS: close through
# nearest confirmed 15m swing (2-candle fractal, same as SMC
# swings) in trade direction within 4h after sweep close.
# Status in words only, no entry advice. Honest note: mechanical
# H1/H4 CRT backtested negative after fees; D1 filtered sample
# was very small. Paper-observe only.
# ==========================================
def crt_status_from(h1, m15):
    if len(h1) < 3 or len(m15) < 20:
        return None
    c1, c2 = h1[-2], h1[-1]
    crh, crl = c1["h"], c1["l"]
    mid = (crh + crl) / 2
    price = m15[-1]["c"]
    out = {"crh": crh, "crl": crl, "mid": mid, "price": price,
           "direction": None, "status": "no_setup", "sweep_extreme": None}
    swept_low = c2["l"] < crl
    swept_high = c2["h"] > crh
    inside = crl <= c2["c"] <= crh
    if swept_low and swept_high:
        out["status"] = "both_swept"
        return out
    if not (swept_low or swept_high):
        out["status"] = "no_sweep"
        return out
    if not inside:
        out["status"] = "closed_outside"
        out["direction"] = "long" if swept_low else "short"
        return out
    direction = "long" if swept_low else "short"
    out["direction"] = direction
    out["sweep_extreme"] = c2["l"] if swept_low else c2["h"]
    sweep_close_t = c2["t"] + 3600000
    # 15m MSS after sweep close, within 4 hours
    sw = smc_swings(m15)
    state = "wait_mss"
    for i, c in enumerate(m15):
        if c["t"] < sweep_close_t:
            continue
        if c["t"] > sweep_close_t + 4 * 3600000:
            state = "expired"
            break
        if direction == "long" and c["c"] < out["sweep_extreme"]:
            state = "invalidated"; break
        if direction == "short" and c["c"] > out["sweep_extreme"]:
            state = "invalidated"; break
        if direction == "long" and c["h"] >= crh:
            state = "target_reached"; break
        if direction == "short" and c["l"] <= crl:
            state = "target_reached"; break
        # nearest confirmed swing before this candle
        refs = [(cf, p) for center, cf, p, k in sw
                if cf < i and ((direction == "long" and k == "high") or (direction == "short" and k == "low"))]
        if refs:
            ref_price = refs[-1][1]
            if direction == "long" and c["c"] > ref_price:
                state = "mss_ready"; break
            if direction == "short" and c["c"] < ref_price:
                state = "mss_ready"; break
    out["status"] = state
    return out

@st.cache_data(ttl=300)
def analyze_crt_pair(pair):
    h1 = fetch_smc_klines(pair, "1h", 50)
    m15 = fetch_smc_klines(pair, "15m", 200)
    if not h1 or not m15:
        return {"pair": pair, "error": True}
    res = crt_status_from(h1, m15)
    if res is None:
        return {"pair": pair, "error": True}
    res["pair"] = pair
    res["error"] = False
    return res

def crt_status_text(r):
    s = r.get("status")
    if s == "mss_ready":
        return t("✅ Sweep + 15m MSS Confirm — Setup ပြည့်ပြီ (Paper စမ်းရန်)", "✅ Sweep + 15m MSS confirmed — setup complete (paper-test)")
    if s == "wait_mss":
        return t("🟡 Sweep ဖြစ်ပြီးပြီ — 15m MSS စောင့်နေတယ်", "🟡 Sweep done — waiting for 15m MSS")
    if s == "no_sweep":
        return t("⏳ Sweep မဖြစ်သေး", "⏳ No sweep yet")
    if s == "both_swept":
        return t("❌ နှစ်ဖက်လုံး Sweep — မယူပါနဲ့", "❌ Both sides swept — skip")
    if s == "closed_outside":
        return t("❌ Range အပြင် ပိတ်သွားပြီ — Setup ပျက်", "❌ Closed outside range — invalid")
    if s == "invalidated":
        return t("❌ Sweep Extreme ပြန်ဖောက်ပြီ — Setup ပျက်", "❌ Sweep extreme broken — invalid")
    if s == "target_reached":
        return t("✔️ Target ရောက်ပြီးသား — နောက် Range စောင့်ပါ", "✔️ Target already reached — wait for next range")
    if s == "expired":
        return t("⌛ MSS အချိန်ကျော်သွားပြီ", "⌛ MSS window expired")
    return t("➖ Setup မရှိ", "➖ No setup")

with tabs[2]:
    st.header(t("📝 Daily Setup — Price Action Checklist Scan", "📝 Daily Setup — Price Action Checklist Scan"))
    st.write(t("တစ်ရက်ကို အကောင်းဆုံး Signal ၁–၃ ခုကို Price Action Checklist (7 ချက်) နဲ့ တိုက်ဆိုင်ပြီး ဆောင်းပါးအတိုပုံစံနဲ့ သုံးသပ်ပေးပါတယ် — PA Checklist သက်သက်ပါ။ SMC Setup ကိုတော့ အောက်မှာ သီးသန့် Section အဖြစ် ပြထားပါတယ် — Strategy နှစ်ခု မရောပါနဲ့။",
               "Scores the best 1–3 signals of the day against the Price Action checklist (7 items), written up as short articles — PA checklist only. SMC setups are shown in a separate section below — keep the two strategies apart."))
    st.warning(t("⚠️ ဒါက Checklist အရ ထွက်လာတဲ့ Signal နဲ့ AI အမြင်/အကြံပြုချက်သာ ဖြစ်ပါတယ် — Chart ပေါ်က Entry/Target/Stop Loss Zone တွေက Swing S/R ကနေ တွက်တဲ့ ရည်ညွှန်းနေရာတွေပဲ၊ ဝင်ဖို့ အကြံပေးတာ မဟုတ်ပါ။ ဝင်မဝင်ဆိုတာ ကိုယ်တိုင်ဆုံးဖြတ်ပါ။",
                "⚠️ These are checklist-based signals with an AI view and suggestions only — the Entry, Target and Stop Loss zones on the chart are swing S/R reference areas, not entry advice. You decide whether to enter."))
    st.caption(t("D1 Trend Bias (MA200 + Slope) နဲ့ ဆန့်ကျင်တဲ့ Setup ဆို ⚠️ သတိပေးစာ ပြတယ် — Uptrend မှာ Long ဦးစားပေး၊ Downtrend မှာ Short ဦးစားပေးပါ။",
                "A setup against the D1 trend bias (MA200 + slope) gets a ⚠️ warning — prefer Long in an uptrend, Short in a downtrend."))
    st.caption(t("H4 Volume က Checklist အမှတ်ထဲ မပါဘူး — Absorption / Climax တွေ့မှသာ သတိပေးစာ ပြတယ်။",
                "H4 volume is not part of the checklist score — it only shows a warning for Absorption / Climax."))
    scope = st.radio(t("ဘယ် Pair တွေ စစ်မလဲ", "Which pairs to scan"),
                     [t("11 Default Pairs", "11 Default Pairs"),
                      t("Whitelist Pairs", "Whitelist Pairs"),
                      t("All 86 Pairs", "All 86 Pairs")],
                     horizontal=True, key="setup_scope")
    if scope.startswith("11"):
        scan_pairs = list(DEFAULT_PAIRS)
    elif scope.startswith("Whitelist"):
        wl, _ = load_whitelist()
        scan_pairs = list(wl) if wl else list(DEFAULT_PAIRS)
    else:
        scan_pairs = list(ALL_PAIRS + FX_PAIRS)
    if scope.startswith("All"):
        st.caption(t("All 86 Pairs စစ်ရင် ပထမအကြိမ် ၁ မိနစ်လောက် ကြာနိုင်ပါတယ် — နောက်အကြိမ်တွေက Cache ထဲက မြန်မြန်ရမယ်။",
                     "Scanning all 86 pairs can take about a minute the first time — later runs are fast from cache."))
    _now_utc = datetime.now(timezone.utc)
    _h4_bucket = _now_utc.replace(hour=(_now_utc.hour // 4) * 4, minute=0, second=0, microsecond=0)
    _next_h4 = _h4_bucket + timedelta(hours=4)
    need_scan = ("setup_results" not in st.session_state
                 or st.session_state.get("setup_scope_saved") != scope
                 or st.session_state.get("setup_h4_bucket") != _h4_bucket.isoformat())
    _manual = st.button(t("🔍 Scan လုပ်မယ် / Refresh", "🔍 Scan / Refresh"), key="setup_scan_btn")
    if _manual or (need_scan and st.session_state.get("setup_h4_bucket") not in (None, _h4_bucket.isoformat())):
        fetch_klines.clear()
        fetch_fx_klines.clear()
    if _manual or need_scan:
        with st.spinner(t(f"Pair {len(scan_pairs)} ခု စစ်နေတယ်…", f"Scanning {len(scan_pairs)} pairs…")):
            res = [analyze_pair_setup(p) for p in scan_pairs]
            st.session_state["setup_results"] = [r for r in res if r]
            st.session_state["setup_scope_saved"] = scope
            st.session_state["setup_h4_bucket"] = _h4_bucket.isoformat()
            st.session_state["setup_time"] = datetime.now(ZoneInfo("Asia/Yangon")).strftime("%d %b %Y, %H:%M")
    st.caption(t(f"🕐 နောက်ဆုံး scan: {st.session_state.get('setup_time', '-')} (Asia/Yangon) • နောက် scan: {_next_h4.astimezone(ZoneInfo('Asia/Yangon')).strftime('%d %b %Y, %H:%M')} (Asia/Yangon) • 4 နာရီတိုင်း အလိုအလျောက် update (H4 candle close)", f"🕐 Last scan: {st.session_state.get('setup_time', '-')} (Asia/Yangon) • Next scan: {_next_h4.astimezone(ZoneInfo('Asia/Yangon')).strftime('%d %b %Y, %H:%M')} (Asia/Yangon) • Auto-updates every 4 hours (H4 candle close)"))
    results = st.session_state.get("setup_results", [])
    if results:
        st.caption(t(f"Scan အချိန်: {st.session_state.get('setup_time', '')} (Yangon) · Pair {len(results)} ခု စစ်ပြီး",
                     f"Scanned at: {st.session_state.get('setup_time', '')} (Yangon) · {len(results)} pairs scanned"))
        ranked = sorted(results, key=lambda r: r["pa_score"], reverse=True)
        complete = [r for r in ranked if r["pa_score"] >= 6 and r["direction"] != "Neutral"]
        if complete:
            st.subheader(t(f"🏆 ဒီနေ့ Signal — {len(complete)} ခု", f"🏆 Today's signals — {len(complete)}"))
            for rank, r in enumerate(complete[:3], 1):
                _sig_mm = "Long Signal (အတက်ဘက်)" if r["direction"] == "Long" else "Short Signal (အကျဘက်)"
                _sig_en = "Long Signal" if r["direction"] == "Long" else "Short Signal"
                _pct = int(r["pa_score"] / 7 * 100); _stars = "★" * round(r["pa_score"] / 7 * 5) + "☆" * (5 - round(r["pa_score"] / 7 * 5)); _col = "#22c55e" if r["direction"] == "Long" else "#ef4444"; _arr = "▲" if r["direction"] == "Long" else "▼"; _medal = ["🥇", "🥈", "🥉"][rank - 1] if rank <= 3 else "🏅"; st.markdown(f'<div style="border:1px solid {_col}66;border-left:6px solid {_col};border-radius:14px;padding:14px 16px;margin:10px 0;background:linear-gradient(135deg,{_col}26,transparent 65%)"><div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center"><span style="font-size:1.35rem;font-weight:800">{_medal} #{rank} {r["pair"]}</span><span style="background:{_col};color:#fff;border-radius:999px;padding:3px 12px;font-weight:700">{_arr} {t(_sig_mm, _sig_en)}</span></div><div style="font-size:1.25rem;color:#f59e0b;letter-spacing:3px;margin:6px 0">{_stars} <span style="font-size:1rem;font-weight:700">{r["pa_score"]}/7 · {_pct}%</span></div><div style="height:10px;border-radius:999px;background:rgba(128,128,128,.25);overflow:hidden"><div style="height:100%;width:{_pct}%;border-radius:999px;background:linear-gradient(90deg,{_col},#f59e0b)"></div></div></div>', unsafe_allow_html=True); _unused_sig = t(f"### {rank}. {r['pair']} — 📡 {_sig_mm} · {r['pa_score']}/7 ✅",
                              f"### {rank}. {r['pair']} — 📡 {_sig_en} · {r['pa_score']}/7 ✅")
                # Trend-bias warning (Wai asked 2026-12-02): counter-trend
                # setups get a warning; aligned setups get a green note.
                _bias = r.get("d1_bias", "Mixed")
                _counter = (r["direction"] == "Long" and _bias == "Down") or (r["direction"] == "Short" and _bias == "Up")
                _aligned = (r["direction"] == "Long" and _bias == "Up") or (r["direction"] == "Short" and _bias == "Down")
                if _counter:
                    st.warning(t(f"⚠️ {'Downtrend' if _bias == 'Down' else 'Uptrend'} Bias (D1 MA200 + Slope) မှာ {'Long' if r['direction'] == 'Long' else 'Short'} Setup — Counter-Trend မို့ သတိထားပါ။ Backtest မှာ ဒီလို Trend ဆန့်ကျင်တဲ့ Setup တွေ ရှုံးနေတတ်တယ်။",
                                 f"⚠️ {'Long' if r['direction'] == 'Long' else 'Short'} setup in a {'downtrend' if _bias == 'Down' else 'uptrend'} bias (D1 MA200 + slope) — counter-trend, be careful. Backtests show these counter-trend setups often lose."))
                elif _aligned:
                    st.success(t(f"✅ {'Uptrend' if _bias == 'Up' else 'Downtrend'} Bias နဲ့ တူတယ် — {'Long' if r['direction'] == 'Long' else 'Short'} ဦးစားပေးရမယ့် အခြေအနေ။",
                                 f"✅ Aligned with the {'uptrend' if _bias == 'Up' else 'downtrend'} bias — prefer {'Long' if r['direction'] == 'Long' else 'Short'} here."))
                # H4 Volume/VSA warning only (Wai decided 2026-12-05):
                # it never changes the 7-item checklist score.
                _vw = r.get("volume_warning")
                if _vw and _vw.get("type") == "Absorption":
                    if r["direction"] == "Long":
                        st.warning(t(f"⚠️ H4 Volume Absorption — Volume ပုံမှန်ထက် {_vw['volume_ratio']:.1f}× များပေမယ့် အပေါ် Wick ရှည်ပြီး Close က အလယ်နားပဲ ပိတ်ထားတယ်။ ဝယ်အားကို Seller စုပ်ယူနေနိုင်လို့ သတိထားပါ။ Checklist အမှတ် မပြောင်းပါ။",
                                     f"⚠️ H4 volume absorption — volume is {_vw['volume_ratio']:.1f}× normal, but the upper wick is long and the close is only near the middle. Sellers may be absorbing buying pressure, so be careful. The checklist score is unchanged."))
                    else:
                        st.warning(t(f"⚠️ H4 Volume Absorption — Volume ပုံမှန်ထက် {_vw['volume_ratio']:.1f}× များပေမယ့် အောက် Wick ရှည်ပြီး Close က အလယ်နားပဲ ပိတ်ထားတယ်။ ရောင်းအားကို Buyer စုပ်ယူနေနိုင်လို့ သတိထားပါ။ Checklist အမှတ် မပြောင်းပါ။",
                                     f"⚠️ H4 volume absorption — volume is {_vw['volume_ratio']:.1f}× normal, but the lower wick is long and the close is only near the middle. Buyers may be absorbing selling pressure, so be careful. The checklist score is unchanged."))
                elif _vw and _vw.get("type") == "Climax":
                    st.warning(t(f"⚠️ H4 Volume Climax — Volume ပုံမှန်ထက် {_vw['volume_ratio']:.1f}×၊ Candle Range {_vw['range_ratio']:.1f}× ဖြစ်ပြီး {'High' if r['direction'] == 'Long' else 'Low'} နားမှာ ရှိနေတယ်။ နောက်ကျပြီး လိုက်ဝင်တာ ဖြစ်နိုင်လို့ သတိထားပါ။ Checklist အမှတ် မပြောင်းပါ။",
                                 f"⚠️ H4 volume climax — volume is {_vw['volume_ratio']:.1f}× normal and the candle range is {_vw['range_ratio']:.1f}× near the {'high' if r['direction'] == 'Long' else 'low'}. Chasing here may be late, so be careful. The checklist score is unchanged."))
                _dist_mm = f"MA200 နဲ့ {r['dist_d1']:+.1f}% ကွာနေတယ်" if r["dist_d1"] is not None else "MA200 data မလုံလောက်"
                _dist_en = f"{r['dist_d1']:+.1f}% from MA200" if r["dist_d1"] is not None else "Not enough MA200 data"
                st.write(t(f"Pattern: {r['pat_names']} · D1 Trend: {'အတက်' if r['d1_up'] else 'အကျ'} · {_dist_mm}",
                           f"Pattern: {r['pat_names']} · D1 trend: {'up' if r['d1_up'] else 'down'} · {_dist_en}"))
                # Zone chart with real closed H4 candles (Wai asked
                # 2026-12-22): Entry / Target / Stop Loss zones with
                # prices beside the chart, plus the live-price line.
                _live = get_live_price(r["pair"])
                _live_price = _live[0] if _live else None
                if not r.get("candles_h4"):
                    # Older cached scan results have no candles attached;
                    # fetch the real closed H4 candles directly.
                    _k = get_pair_klines(r["pair"], "4h", 60)
                    if _k:
                        r = dict(r)
                        r["candles_h4"] = [tuple(x[:4])
                                           for x in closed_candles(_k)[-42:]]
                _chart_svg = _setup_zones(r)
                if _chart_svg:
                    _ez, _sz, _tz = _chart_svg; st.markdown('<div style="display:flex;gap:10px;flex-wrap:wrap;margin:10px 0">' + ''.join(f'<div style="flex:1 1 150px;border:1px solid {_zc}66;border-top:5px solid {_zc};border-radius:14px;padding:12px;text-align:center;background:linear-gradient(160deg,{_zc}26,transparent 70%)"><div style="font-size:1.4rem">{_zi}</div><div style="font-weight:800;color:{_zc}">{_zt}</div><div style="font-size:1.05rem;font-weight:700;margin-top:4px">{smc_fmt_price(_zv[0])} – {smc_fmt_price(_zv[1])}</div></div>' for _zi, _zt, _zv, _zc in [("🎯", "Entry Zone", _ez, "#3b82f6"), ("🛑", "Stop Loss Zone", _sz, "#ef4444"), ("🏆", "TP Zone", _tz, "#22c55e")]) + '</div>', unsafe_allow_html=True); chart_link_buttons(r["pair"]); _unused_img = dict(
                             use_container_width=True)
                    _unused_cap = t("Candle တွေက Exchange က တကယ့် H4 Candle တွေ (ပိတ်ပြီးသား နောက်ဆုံး 36 လုံး) ပါ။ မျဉ်းပြတ် A = Plan အတိုင်း သွားမယ့် ခန့်မှန်းလမ်းကြောင်း၊ B = Plan ပျက်မယ့် လမ်းကြောင်း။ Entry Zone မှာ H4 Confirmation ရမှ ဝင်ဖို့ စဉ်းစားပါ။ Zone တွေက ရည်ညွှန်းနေရာပဲ၊ ဝင်ဖို့ အကြံပေးတာ မဟုတ်ပါ။",
                                 "Candles are the actual closed H4 candles from the exchange feed (last 36). Dashed path A = projected plan path, B = plan-invalid path. Only consider entering after H4 confirmation in the entry zone. Zones are reference areas, not entry advice.")
                _unused_what = (t("**ဘာတွေ့ရလဲ:** ", "**What the chart shows:** ") +
                         (t(f"D1 Trend က {'အတက်' if r['d1_up'] else 'အကျ'} ဘက်မှာ ရှင်းတယ်။ H4 ကလည်း {'တူညီတဲ့ ဘက်' if r['h4_up'] == r['d1_up'] else 'ဆန့်ကျင်ဘက်'} မှာရှိတယ်။ Pattern: {r['pat_names']}။",
                            f"D1 trend is clearly {'up' if r['d1_up'] else 'down'}. H4 is on the {'same' if r['h4_up'] == r['d1_up'] else 'opposite'} side. Pattern: {r['pat_names']}.")))
                st.write(t("**PA Checklist** (Tab 1 Rulebook အရ)", "**PA Checklist** (per Tab 1 rulebook)"))
                st.dataframe(_checklist_rows(r["pa"]), hide_index=True, use_container_width=True)
                # AI view / suggestion — words only, never prices (Wai asked 2026-12-03).
                if _aligned:
                    _ai_trend_mm = "D1 Trend နဲ့ H4 က တစ်ဘက်တည်း ဖြစ်ပြီး Pattern လည်း Trend ဘက်မှာပဲ ပေါ်နေလို့ Signal က အားကောင်းတဲ့ ဘက်မှာ ရှိတယ်။"
                    _ai_trend_en = "D1 trend and H4 agree and the pattern is in the trend direction, so the signal is on the strong side."
                elif _counter:
                    _ai_trend_mm = "D1 Trend နဲ့ ဆန့်ကျင်နေတဲ့ Signal မို့ သတိထားပါ — Backtest မှာ ဒီလို Trend ဆန့်ကျင်တဲ့ Setup တွေ ရှုံးနေတတ်တယ်။ အတည်ပြုချက် ပိုစောင့်ဖို့ လိုတယ်။"
                    _ai_trend_en = "This signal goes against the D1 trend — be careful. Backtests show these counter-trend setups often lose, so wait for stronger confirmation."
                else:
                    _ai_trend_mm = "D1 Bias မရှင်းဘူး (Mixed) — Trend မရှင်းတဲ့ အချိန်မို့ အတည်ပြုချက် ပိုလိုတယ်။"
                    _ai_trend_en = "The D1 bias is unclear (mixed) — with no clear trend, stronger confirmation is needed."
                if r["direction"] == "Long":
                    _ai_watch_mm = "စောင့်ကြည့်ရန်: နောက် H4 Candle ၁–၂ လုံး အတက်ဘက်ကို ဆက်ပိတ်မလား၊ ကိုယ့် S/R Zone နားမှာ ဘယ်လို တုံ့ပြန်လဲ ကြည့်ပါ။ Pattern Candle ရဲ့ အနိမ့် (သို့) အနီးဆုံး Swing Low အောက် ကျော်သွားရင် ဒီ Signal ရဲ့ အကြောင်းပြချက် ပျက်သွားပြီလို့ ယူဆပါ။"
                    _ai_watch_en = "Watch for: whether the next 1–2 H4 candles keep closing up, and how price reacts near your S/R zones. If price breaks below the pattern candle's low (or the nearest swing low), treat this signal as invalid."
                else:
                    _ai_watch_mm = "စောင့်ကြည့်ရန်: နောက် H4 Candle ၁–၂ လုံး အကျဘက်ကို ဆက်ပိတ်မလား၊ ကိုယ့် S/R Zone နားမှာ ဘယ်လို တုံ့ပြန်လဲ ကြည့်ပါ။ Pattern Candle ရဲ့ အမြင့် (သို့) အနီးဆုံး Swing High အထက် ကျော်သွားရင် ဒီ Signal ရဲ့ အကြောင်းပြချက် ပျက်သွားပြီလို့ ယူဆပါ။"
                    _ai_watch_en = "Watch for: whether the next 1–2 H4 candles keep closing down, and how price reacts near your S/R zones. If price breaks above the pattern candle's high (or the nearest swing high), treat this signal as invalid."
                st.write(t("**🤖 AI အမြင် / အကြံပြုချက်:** " + _ai_trend_mm + " " + _ai_watch_mm,
                           "**🤖 AI view / suggestion:** " + _ai_trend_en + " " + _ai_watch_en))
                st.caption(t("ဒါက အကြံပြုချက်သာ — Zone တွေက ရည်ညွှန်းနေရာတွေပဲ။ ဝင်မဝင်ကို ကိုယ်တိုင်ဆုံးဖြတ်ပါ။",
                             "This is a suggestion only — the zones are reference areas. You decide whether to enter."))
                st.write(t("**စောင့်ကြည့်ရမယ့် အချက်:** ကိုယ့် S/R Zone နဲ့ တိုက်ဆိုင်စစ်ပါ၊ Tab 2 မှာ ဒီနေ့ အရေးကြီး သတင်း (CPI / FOMC / NFP) ရှိမရှိ ကြည့်ပါ၊ London / NY Killzone (ရာသီအလိုက် အချိန်ရွေ့တယ်) မှာ ဈေးဘယ်လို တုံ့ပြန်လဲ စောင့်ပါ။",
                           "**What to watch:** check against your own S/R zones, check Tab 2 for any high-impact news today (CPI / FOMC / NFP), and watch how price reacts in the London / NY killzones (times shift with daylight saving)."))
                st.markdown("---")
        else:
            st.info(t("📭 ဒီနေ့ Checklist ပြည့်စုံတဲ့ (6/7 အထက်) Setup မရှိဘူး — မဝင်တာက အကောင်းဆုံး ဆုံးဖြတ်ချက်ပါ။ မနက်ဖြန် ပြန်စစ်ပါ။",
                      "📭 No setup scored 6/7 or higher today — not trading is the best decision. Check again tomorrow."))
        st.subheader(t("📋 Pair အားလုံး အဆင့်သတ်မှတ်ချက်", "📋 All pairs ranked"))
        table = pd.DataFrame([{
            "Pair": r["pair"],
            t("Direction", "Direction"): r["direction"],
            "PA": f"{r['pa_score']}/7",
            t("D1 Bias", "D1 Bias"): (("📈 Up" if r.get("d1_bias") == "Up" else ("📉 Down" if r.get("d1_bias") == "Down" else "➖ Mixed"))
                                     + (" ⚠️" if (r["direction"] == "Long" and r.get("d1_bias") == "Down") or (r["direction"] == "Short" and r.get("d1_bias") == "Up") else "")),
        } for r in ranked])
        st.markdown(''.join(f'<div style="border:1px solid {"#22c55e" if r["direction"] == "Long" else "#ef4444"}66;border-left:6px solid {"#22c55e" if r["direction"] == "Long" else "#ef4444"};border-radius:14px;padding:12px 14px;margin:8px 0;background:linear-gradient(135deg,{"#22c55e" if r["direction"] == "Long" else "#ef4444"}1f,transparent 65%)"><div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center"><span style="font-size:1.15rem;font-weight:800">{["🥇", "🥈", "🥉"][_i - 1] if _i <= 3 else "🏅"} #{_i} {r["pair"]}</span><span style="background:{"#22c55e" if r["direction"] == "Long" else "#ef4444"};color:#fff;border-radius:999px;padding:2px 11px;font-weight:700">{"▲" if r["direction"] == "Long" else "▼"} {r["direction"]}</span><span style="border:1px solid rgba(128,128,128,.5);border-radius:999px;padding:2px 11px">D1 {"📈 Up" if r.get("d1_bias") == "Up" else "📉 Down" if r.get("d1_bias") == "Down" else "➖ Mixed"}{" ⚠️" if (r["direction"] == "Long" and r.get("d1_bias") == "Down") or (r["direction"] == "Short" and r.get("d1_bias") == "Up") else ""}</span></div><div style="color:#f59e0b;font-size:1.15rem;letter-spacing:3px;margin:5px 0">{"★" * round(r["pa_score"] / 7 * 5) + "☆" * (5 - round(r["pa_score"] / 7 * 5))} <span style="font-size:.95rem;font-weight:700">PA {r["pa_score"]}/7 · {int(r["pa_score"] / 7 * 100)}%</span></div><div style="height:9px;border-radius:999px;background:rgba(128,128,128,.25);overflow:hidden"><div style="height:100%;width:{int(r["pa_score"] / 7 * 100)}%;border-radius:999px;background:linear-gradient(90deg,{"#22c55e" if r["direction"] == "Long" else "#ef4444"},#f59e0b)"></div></div></div>' for _i, r in enumerate(ranked, 1)), unsafe_allow_html=True)
        # --- SMC Setup section (Wai asked 2026-12-18) ---
        # Separate strategy from the PA checklist above: H1 bias +
        # order block zone, M15 sweep/MSS status in words only.
        st.subheader(t("🧭 SMC Setup — H1 Bias + Order Block, M15 Entry Status",
                       "🧭 SMC Setup — H1 bias + order block, M15 entry status"))
        st.write(t("PA Checklist နဲ့ သီးသန့် Strategy ပါ — H1 မှာ BOS နဲ့ Direction (Bias) သတ်မှတ်ပြီး Order Block Zone ဆွဲတယ်။ M15 မှာ ဈေး Zone ထဲ ပြန်လာ၊ Liquidity Sweep ဖြစ်၊ MSS Confirm ဖြစ်မှ Setup Ready လို့ ပြတယ်။",
                   "A separate strategy from the PA checklist: H1 BOS sets the direction (bias) and the order block zone. On M15, price must return to the zone, sweep liquidity, then confirm with an MSS before a setup counts as ready."))
        st.caption(t("Entry/SL/TP ဈေးအတိအကျ မပြပါ — Bias၊ Zone နဲ့ အခြေအနေကိုပဲ စာနဲ့ပြတယ်။ Backtest တစ်ခုတည်းအရ ရွှေ (XAU) မှာ ဒီနည်း အရှုံးထွက်ခဲ့ပြီး Crypto မှာတော့ အမြတ်ကျန်ခဲ့တယ် — အာမခံချက် မဟုတ်ပါ။",
                     "No exact entry, stop-loss or take-profit prices — only bias, zone and status in words. In one backtest this method lost on gold (XAU) and made money on crypto — not a guarantee."))
        with st.spinner(t("SMC Setup စစ်နေတယ်…", "Checking SMC setups…")):
            smc_results = [analyze_smc_pair(p) for p in DEFAULT_PAIRS]
        smc_ready = [r for r in smc_results if not r.get("error") and r.get("status") == "mss_ready"]
        if smc_ready:
            for r in smc_ready:
                _dir_mm = "Long (အတက်ဘက်)" if r["bias"] == "long" else "Short (အကျဘက်)"
                _dir_en = "Long" if r["bias"] == "long" else "Short"
                st.success(t(f"✅ {r['pair']} — SMC {_dir_mm} Setup Ready (MSS Confirm ပြီးပြီ)။ ကိုယ့် S/R Zone နဲ့ တိုက်ဆိုင်စစ်ပြီး ကိုယ်တိုင် ဆုံးဖြတ်ပါ။",
                             f"✅ {r['pair']} — SMC {_dir_en} setup ready (MSS confirmed). Cross-check with your own S/R zones and decide yourself."))
        else:
            st.info(t("📭 အခု SMC Setup Ready (MSS Confirm) ဖြစ်နေတဲ့ Pair မရှိဘူး — Zone/Sweep/MSS အဆင့်ဆင့် စောင့်နေတဲ့ Pair တွေကို အောက်မှာ ကြည့်ပါ။",
                      "📭 No pair has an SMC setup ready (MSS confirmed) right now — see below which pairs are waiting at the zone, sweep or MSS stage."))
        def _smc_bias_text(r):
            if r.get("error"):
                return "—"
            if r.get("bias") == "long":
                return t("📈 Bullish (Long)", "📈 Bullish (Long)")
            if r.get("bias") == "short":
                return t("📉 Bearish (Short)", "📉 Bearish (Short)")
            return t("➖ Neutral", "➖ Neutral")
        def _smc_zone_text(r):
            if r.get("error") or r.get("zlo") is None:
                return "—"
            return f"{smc_fmt_price(r['zlo'])} – {smc_fmt_price(r['zhi'])}"
        def _smc_dist_text(r):
            if r.get("error") or r.get("dist_pct") is None:
                return "—"
            if r["dist_side"] == "in":
                return t("Zone ထဲမှာ", "Inside zone")
            side_mm = "အပေါ်" if r["dist_side"] == "above" else "အောက်"
            side_en = "above" if r["dist_side"] == "above" else "below"
            return t(f"Zone ရဲ့ {side_mm} {r['dist_pct']:.2f}%", f"{r['dist_pct']:.2f}% {side_en} zone")
        smc_table = pd.DataFrame([{
            "Pair": r["pair"],
            t("H1 Bias", "H1 Bias"): _smc_bias_text(r),
            t("Order Block Zone", "Order Block Zone"): _smc_zone_text(r),
            t("Zone နဲ့ ကွာဝေး", "Distance to Zone"): _smc_dist_text(r),
            t("M15 အခြေအနေ", "M15 Status"): (t("⚠️ Data မရ", "⚠️ Data unavailable")
                                               if r.get("error") else smc_status_text(r)),
        } for r in smc_results])
        st.dataframe(smc_table, hide_index=True, use_container_width=True)
        st.caption(t("အဆင့်တွေ: ⏳ Zone စောင့် → 🟡 Zone ထဲရောက်/Sweep စောင့် → 🟡 Sweep ပြီး MSS စောင့် → ✅ MSS Confirm = Setup Ready။ Data က ၅ မိနစ် Cache နဲ့ ပြတယ်။",
                     "Stages: ⏳ waiting for zone → 🟡 in zone, waiting for sweep → 🟡 sweep done, waiting for MSS → ✅ MSS confirmed = setup ready. Data is cached for 5 minutes."))
        # --- CRT Setup section (Wai asked 2026-12-27) ---
        st.subheader(t("🕯️ CRT Setup — H1 Range/Sweep, 15m MSS Status",
                       "🕯️ CRT Setup — H1 range/sweep, 15m MSS status"))
        st.write(t("PA/SMC နဲ့ သီးသန့် Strategy ပါ — နောက်ဆုံး ပိတ်ပြီးသား H1 Candle နှစ်လုံးကို ကြည့်တယ်: Candle 1 က Range, Candle 2 က တစ်ဖက် Sweep လုပ်ပြီး Range ထဲ ပြန်ပိတ်ရင် Setup စတယ်။ ပြီးမှ 15m MSS Confirm ကို စောင့်တယ်။",
                   "A separate strategy from PA/SMC: it reads the last two closed H1 candles — Candle 1 is the range, and if Candle 2 sweeps one side and closes back inside, a setup starts. Then it waits for 15m MSS confirmation."))
        st.caption(t("⚠️ Backtest သတိပေးချက်: Mechanical H1/H4 CRT က Fee ထည့်ရင် အရှုံးထွက်ခဲ့ပြီး D1 Filtered က Sample အရမ်းသေးပါတယ်။ Paper-observe အရင် လုပ်ပါ — ဒါက ဝင်ဖို့ အကြံပေးတာ မဟုတ်ပါ။ Range/50% ဈေးတွေက ရည်ညွှန်းနေရာပဲ ဖြစ်ပါတယ်။",
                     "⚠️ Backtest warning: mechanical H1/H4 CRT lost after fees in testing, and the filtered D1 sample was very small. Paper-observe first — this is not entry advice. Range/50% prices are reference levels only."))
        with st.spinner(t("CRT Setup စစ်နေတယ်…", "Checking CRT setups…")):
            crt_results = [analyze_crt_pair(p) for p in DEFAULT_PAIRS]
        crt_ready = [r for r in crt_results if not r.get("error") and r.get("status") == "mss_ready"]
        if crt_ready:
            for r in crt_ready:
                _dir_mm = "Long (အတက်ဘက်)" if r["direction"] == "long" else "Short (အကျဘက်)"
                _dir_en = "Long" if r["direction"] == "long" else "Short"
                st.success(t(f"✅ {r['pair']} — CRT {_dir_mm} Sweep + 15m MSS Confirm ပြီးပြီ။ Paper မှာ မှတ်ပြီး ကိုယ်တိုင် ဆုံးဖြတ်ပါ။",
                             f"✅ {r['pair']} — CRT {_dir_en} sweep + 15m MSS confirmed. Log it on paper and decide yourself."))
        else:
            st.info(t("📭 အခု CRT Setup ပြည့်စုံ (Sweep + 15m MSS) တဲ့ Pair မရှိဘူး — အောက်မှာ Pair အလိုက် အခြေအနေ ကြည့်ပါ။",
                      "📭 No pair has a complete CRT setup (sweep + 15m MSS) right now — see each pair's status below."))
        def _crt_dir_text(r):
            if r.get("error") or not r.get("direction"):
                return "—"
            return t("📈 Long", "📈 Long") if r["direction"] == "long" else t("📉 Short", "📉 Short")
        def _crt_range_text(r):
            if r.get("error"):
                return "—"
            return f"{smc_fmt_price(r['crl'])} – {smc_fmt_price(r['crh'])}"
        crt_table = pd.DataFrame([{
            "Pair": r["pair"],
            t("Direction", "Direction"): _crt_dir_text(r),
            t("H1 Range (CRL–CRH)", "H1 Range (CRL–CRH)"): _crt_range_text(r),
            "50%": ("—" if r.get("error") else smc_fmt_price(r["mid"])),
            t("အခြေအနေ", "Status"): (t("⚠️ Data မရ", "⚠️ Data unavailable")
                                        if r.get("error") else crt_status_text(r)),
        } for r in crt_results])
        st.dataframe(crt_table, hide_index=True, use_container_width=True)
        st.caption(t("အဆင့်တွေ: ⏳ Sweep စောင့် → 🟡 Sweep ပြီး 15m MSS စောင့် → ✅ MSS Confirm = Setup ပြည့်။ Data က ၅ မိနစ် Cache နဲ့ ပြတယ်။",
                     "Stages: ⏳ waiting for sweep → 🟡 sweep done, waiting for 15m MSS → ✅ MSS confirmed = setup complete. Data is cached for 5 minutes."))
    st.subheader(t("✅ ကိုယ်တိုင်စစ်ရန် — App က အလိုလို မစစ်နိုင်တာတွေ", "✅ Check yourself — what the app cannot check"))
    st.write(t("• ကိုယ့် **S/R Zone** တွေ — ဈေးက Zone နားမှာ ရှိလား၊ Zone ကို ဖောက်ပြီးပြီလား\n• **Tab 2 သတင်း** — ဒီနေ့ CPI / FOMC / NFP လို အရေးကြီး Event ရှိလား\n• **Session အချိန်** — London / NY Killzone (ရာသီအလိုက် အချိန်ရွေ့တယ်) မှာ ဝင်မလား\n• **စိတ်အခြေအနေ** — စိတ်အေးနေလား၊ အရှုံးကို လက်ခံနိုင်လား (Tab 4 ကြည့်ပါ)",
               "• Your own **S/R zones** — is price at a zone, or has it broken one?\n• **Tab 2 news** — any high-impact event today (CPI / FOMC / NFP)?\n• **Session timing** — entering in the London / NY killzone (times shift with daylight saving)?\n• **Mindset** — calm, and able to accept a loss? (see Tab 4)"))
    st.subheader(t("🛡️ Risk Management + Psychology သတိပေးချက်", "🛡️ Risk Management + Psychology reminder"))
    st.write(t("• Risk တစ်ကြိမ်ကို **1%** ပဲ — ဥပမာ $1,000 Account ဆို $10 (Lot Size Calculator နဲ့ တွက်ပါ)\n• **R:R အနည်းဆုံး 1:2** — 1:2 မပြည့်ရင် မဝင်တာ ပိုကောင်းတယ်\n• **တစ်ကြိမ်မှာ Position တစ်ခု** ပဲ — တစ်နေ့ **အများဆုံး 1 Trade**\n• **တစ်နေ့ အရှုံး ၂ ကြိမ်** ပြည့်ရင် ရပ်ပါ — **Stop Loss ကို ဘယ်တော့မှ မရွှေ့ပါနဲ့**\n• အရှုံးခံရင် စိတ်မပူပါနဲ့ — Loss တစ်ခုက Plan ရဲ့ အစိတ်အပိုင်းပါ၊ Revenge Trade မလုပ်ပါနဲ့",
               "• Risk only **1%** per trade — e.g. on a $1,000 account that's $10 (size it with a lot size calculator)\n• **R:R at least 1:2** — if it doesn't reach 1:2, skipping is better\n• **One position at a time** — at most **1 trade a day**\n• Stop after **2 losses in a day** — and **never move your stop-loss**\n• A loss is part of the plan, not a failure — no revenge trading"))
    st.caption(t("ဒီ Tab က စာရင်းအင်းနဲ့ တွက်ချက်မှုအရ သုံးသပ်ချက်သာ — ဈေးကွက်က အမြဲ မှန်တယ်လို့ အာမမခံပါ။ ကိုယ့် Analysis နဲ့ အတည်ပြုပြီးမှ ဆုံးဖြတ်ပါ။",
                "This tab is a statistical, rules-based review only — the market is never guaranteed. Confirm with your own analysis before deciding."))

# ==========================================
# TAB 8: Financial Literacy (basic -> advanced)
# ==========================================
with tabs[7]:
    st.header(t("💰 ငွေကြေး ပညာပေး", "💰 Financial Literacy"))
    st.write(t("Trading လုပ်နေပေမယ့် ငွေကြေးအကြောင်း အခြေခံကနေ အဆင့်မြင့်အထိ နားလည်ဖို့ လိုတယ် — အခြေခံ ၈ ခန်း၊ အလယ်အလတ် ၈ ခန်း၊ အဆင့်မြင့် ၈ ခန်း၊ စုစုပေါင်း ၂၄ ခန်း။ တစ်နေ့ တစ်ခန်း ဖတ်သွားပါ။",
               "Trading alone is not enough — understand money from basics to advanced: 8 basic, 8 intermediate, 8 advanced lessons, 24 in total. Read one a day."))
    FIN_LEVELS = ["basic", "inter", "adv"]
    FIN_LABELS = {"basic": t("🟢 အခြေခံ (၈ ခန်း)", "🟢 Basics (8)"),
                  "inter": t("🟡 အလယ်အလတ် (၈ ခန်း)", "🟡 Intermediate (8)"),
                  "adv": t("🔴 အဆင့်မြင့် (၈ ခန်း)", "🔴 Advanced (8)")}
    LESSONS_ALL = FIN_LESSONS if _is_mm else FIN_LESSONS_EN
    # v5.9.1: language-specific selectbox key (same stale-widget-state fix as Tab 4).
    _fin_sel_key = "fin_sel_mm" if _is_mm else "fin_sel_en"
    if "fin_idx" in st.session_state and _fin_sel_key not in st.session_state:
        st.session_state[_fin_sel_key] = st.session_state["fin_idx"]
    _today_g = datetime.now(YGN).timetuple().tm_yday % len(LESSONS_ALL)
    _today_lesson = LESSONS_ALL[_today_g]
    if "fin_level" not in st.session_state:
        st.session_state["fin_level"] = _today_lesson["level"]
        _tl = [l for l in LESSONS_ALL if l["level"] == _today_lesson["level"]]
        st.session_state["fin_idx"] = _tl.index(_today_lesson)
        st.session_state[_fin_sel_key] = st.session_state["fin_idx"]
        st.session_state["fin_level_saved"] = _today_lesson["level"]
    # NOTE: read the level from session_state BEFORE any widget is created,
    # and render the level radio AFTER the nav buttons — the "today" button
    # sets st.session_state["fin_level"], which Streamlit forbids AFTER the
    # radio widget with that key has been instantiated in the same run.
    level = st.session_state["fin_level"]
    lessons = [l for l in LESSONS_ALL if l["level"] == level]
    nav1, nav2, nav3 = st.columns(3)
    if nav1.button(t("⬅️ အရင်တစ်ခန်း", "⬅️ Previous"), key="fin_prev"):
        st.session_state["fin_idx"] = (st.session_state["fin_idx"] - 1) % len(lessons)
        st.session_state[_fin_sel_key] = st.session_state["fin_idx"]
        st.rerun()
    if nav2.button(t("📅 ဒီနေ့ သင်ခန်းစာ", "📅 Today's lesson"), key="fin_today"):
        _g = datetime.now(YGN).timetuple().tm_yday % len(LESSONS_ALL)
        _les = LESSONS_ALL[_g]
        _ll = [l for l in LESSONS_ALL if l["level"] == _les["level"]]
        st.session_state["fin_level"] = _les["level"]
        st.session_state["fin_level_saved"] = _les["level"]
        st.session_state["fin_idx"] = _ll.index(_les)
        st.session_state[_fin_sel_key] = st.session_state["fin_idx"]
        st.rerun()
    if nav3.button(t("နောက်တစ်ခန်း ➡️", "Next ➡️"), key="fin_next"):
        st.session_state["fin_idx"] = (st.session_state["fin_idx"] + 1) % len(lessons)
        st.session_state[_fin_sel_key] = st.session_state["fin_idx"]
        st.rerun()
    level = st.radio(t("အဆင့် ရွေးပါ", "Choose a level"), FIN_LEVELS,
                     format_func=lambda l: FIN_LABELS[l], horizontal=True, key="fin_level")
    lessons = [l for l in LESSONS_ALL if l["level"] == level]
    if st.session_state.get("fin_level_saved") != level:
        st.session_state["fin_idx"] = 0
        st.session_state[_fin_sel_key] = 0
        st.session_state["fin_level_saved"] = level

    def _fin_pick():
        st.session_state["fin_idx"] = st.session_state[_fin_sel_key]

    st.selectbox(t("သင်ခန်းစာ ရွေးပါ", "Choose a lesson"),
                 options=list(range(len(lessons))),
                 format_func=lambda i: lessons[i]["title"],
                 key=_fin_sel_key, on_change=_fin_pick)
    try:
        _fi = int(st.session_state["fin_idx"]) % len(lessons)
    except (KeyError, TypeError, ValueError):
        _fi = 0
    st.session_state["fin_idx"] = _fi
    les = lessons[_fi]
    _gpos = LESSONS_ALL.index(les) + 1
    st.subheader(f"📖 {les['title']}")
    st.caption(t(f"{FIN_LABELS[level]} · {len(lessons)} ခန်းထဲက {st.session_state['fin_idx'] + 1} ခန်းမြောက် · စုစုပေါင်း ၂၄ ခန်းထဲက {_gpos} ခန်းမြောက်", f"{FIN_LABELS[level]} · Lesson {st.session_state['fin_idx'] + 1} of {len(lessons)} · {_gpos} of 24 in total"))
    for _p in les["body"]:
        st.write(_p)
    st.success(f"💡 {t('အဓိက မှတ်ချက်', 'Key takeaway')}: {les['takeaway']}")
    st.info(f"👉 {t('ကိုယ့်အတွက်', 'For you')}: {les['apply']}")

# ==========================================
# TAB 7: Backtesting — App suggestion vs Market,
# Discipline vs No discipline (Wai asked 2026-12-01)
# ==========================================
def backtest_outcome(direction, entry, sl, tp, forward_4h, rr, max_candles=60):
    """Walk forward 4H candles after the signal.
    Returns (outcome, r_multiple, n_candles). outcome: 'TP' | 'SL' | 'Open'.
    Conservative rule: if one candle touches both TP and SL, SL counts first."""
    for i, k in enumerate(forward_4h[:max_candles], 1):
        o, h, l, c = k[:4]
        if direction == "Long":
            if l <= sl:
                return ("SL", -1.0, i)
            if h >= tp:
                return ("TP", rr, i)
        else:
            if h >= sl:
                return ("SL", -1.0, i)
            if l <= tp:
                return ("TP", rr, i)
    return ("Open", 0.0, min(len(forward_4h), max_candles))


@st.cache_data(ttl=3600)
def run_backtest(pairs_key, days, entry_mode="close", min_score=5):
    """Simulate Tab 3 PA signals over the last `days` days.
    For each day (at the D1 close, 06:30 Yangon) and each pair, run the same
    Tab 3 checklist on candles up to that close, then check what the market
    actually did over the next 10 days (60 x 4H candles).
    Fixed Risk 1% / Profit 2% (R:R 1:2) — Wai asked 2026-12-01:
    SL = entry ∓1%, TP = entry ±2% for every trade.
    entry_mode 'close': enter at the H4 close price (market).
    entry_mode 'limit': limit order at 50% of the signal H4 candle's range
    below/above the close (Wai asked 2026-12-02) — fills only if price
    touches it within the next 6 x 4H candles (24h); otherwise 'No Fill'
    (not counted). Outcome is checked from the fill candle onward.
    min_score: a setup counts as 'complete' only at this PA score or above
    (5 or 6 out of 7 — Wai asked 2026-12-02 to test 6/7).
    Returns a list of trade dicts (App suggestion + market outcome), or None."""
    trades = []
    for pair in pairs_key:
        if pair in FX_PAIRS:
            k1d = fetch_fx_klines(pair, "1d")
            k4h = fetch_fx_klines(pair, "4h")
        else:
            # D1 needs 200 (MA200) + `days` candles; 4H needs 6/day + outcome window.
            k1d = fetch_klines(pair, "1d", 220 + days)
            k4h = fetch_klines(pair, "4h", (days + 10) * 6 + 60)
        if not k1d or not k4h:
            continue
        c1d = closed_candles(k1d)
        c4h = closed_candles(k4h)
        if len(c1d) < 60 + days or len(c4h) < 100:
            continue
        for i in range(len(c1d) - days, len(c1d)):
            day_close_ms = c1d[i][4]
            d1_slice = c1d[:i + 1]
            h4_slice = [k for k in c4h if k[4] <= day_close_ms]
            if len(h4_slice) < 60:
                continue
            res = analyze_setup_from(d1_slice, h4_slice, pair)
            if not res or res["direction"] == "Neutral":
                continue
            # Fixed Risk 1% / Profit 2% (R:R 1:2): SL = entry ∓1%,
            # TP = entry ±2%. Undisciplined widens SL to 2%.
            entry_close = res["price"]
            fwd = [k for k in c4h if k[4] > day_close_ms]
            label = datetime.fromtimestamp((day_close_ms - 86400000) / 1000, tz=ZoneInfo("UTC")).astimezone(YGN).strftime("%d %b")
            if entry_mode == "limit":
                # Limit at 50% of the signal H4 candle's range (half-candle
                # pullback): Long = close - 0.5*range, Short = close + 0.5*range.
                h4_last = h4_slice[-1]
                rng = h4_last[1] - h4_last[2]
                limit = entry_close - 0.5 * rng if res["direction"] == "Long" else entry_close + 0.5 * rng
                fill_idx = None
                for j, k in enumerate(fwd[:6]):  # 24h to fill, else cancel
                    if (res["direction"] == "Long" and k[2] <= limit) or \
                       (res["direction"] == "Short" and k[1] >= limit):
                        fill_idx = j
                        break
                if fill_idx is None:
                    sl_nf = limit * 0.99 if res["direction"] == "Long" else limit * 1.01
                    tp_nf = limit * 1.02 if res["direction"] == "Long" else limit * 0.98
                    trades.append({"ts": day_close_ms, "date": label, "pair": pair,
                                   "direction": res["direction"], "score": res["pa_score"],
                                   "bias": res["d1_bias"], "fill": None,
                                   "entry": limit, "sl": sl_nf, "tp": tp_nf, "rr": 2.0,
                                   "outcome": "No Fill", "r": 0.0,
                                   "outcome_wide": "No Fill", "r_wide": 0.0,
                                   "complete": res["pa_score"] >= min_score})
                    continue
                entry = limit
                fwd_out = fwd[fill_idx:]
                fill = fill_idx + 1  # candles waited for the fill
            else:
                entry = entry_close
                fwd_out = fwd
                fill = None
            if res["direction"] == "Long":
                sl, tp = entry * 0.99, entry * 1.02
                sl_wide = entry * 0.98
            else:
                sl, tp = entry * 1.01, entry * 0.98
                sl_wide = entry * 1.02
            outcome, r_mult, _ = backtest_outcome(res["direction"], entry, sl, tp, fwd_out, 2.0)
            out_w, r_w, _ = backtest_outcome(res["direction"], entry, sl_wide, tp, fwd_out, 2.0)
            if out_w == "SL":
                r_w = -2.0  # widened stop loses 2% of account (2R at 1% risk)
            trades.append({"ts": day_close_ms, "date": label, "pair": pair,
                           "direction": res["direction"], "score": res["pa_score"],
                           "bias": res["d1_bias"], "fill": fill,
                           "entry": entry, "sl": sl, "tp": tp, "rr": 2.0,
                           "outcome": outcome, "r": r_mult,
                           "outcome_wide": out_w, "r_wide": r_w,
                           "complete": res["pa_score"] >= min_score})
    return trades or None


def simulate_backtest(trades, mode, start_equity=1000.0):
    """Both paths use fixed Risk 1% / Profit 2% (R:R 1:2).
    mode 'disc': complete setups only (min_score+), 1 trade/day (best score),
    1% risk, SL never moved.
    mode 'undisc': any signal, up to 3 trades/day, 1% risk, SL widened
    to 2% (a loss costs 2R instead of 1R).
    Returns (equity_curve, stats, picked) — picked is the list of
    (trade, outcome, r_mult) actually counted, for the Long/Short split."""
    by_day = {}
    for tr in trades:
        by_day.setdefault(tr["ts"], []).append(tr)
    equity = start_equity
    curve = [equity]
    n = wins = 0
    total_r = 0.0
    peak = equity
    max_dd = 0.0
    picked = []
    for ts in sorted(by_day):
        day = sorted(by_day[ts], key=lambda x: (-x["score"], -(x["rr"] or 0)))
        if mode == "disc":
            picks = [x for x in day if x["complete"]][:1]
        else:
            picks = day[:3]
        for tr in picks:
            if mode == "disc":
                out, r_mult = tr["outcome"], tr["r"]
            else:
                out, r_mult = tr["outcome_wide"], tr["r_wide"]
            if out in ("Open", "No Fill"):
                continue
            n += 1
            equity += r_mult * 0.01 * equity
            total_r += r_mult
            if out == "TP":
                wins += 1
            peak = max(peak, equity)
            if peak > 0:
                max_dd = max(max_dd, (peak - equity) / peak * 100)
            curve.append(equity)
            picked.append((tr, out, r_mult))
    stats = {"trades": n, "wins": wins,
             "win_rate": (wins / n * 100) if n else 0.0,
             "total_r": total_r, "final": equity,
             "pnl": equity - start_equity, "max_dd": max_dd}
    return curve, stats, picked


def _dir_split(picked, start_equity=1000.0):
    """Per-direction stats (Long vs Short) for the trades a path actually
    took — each side re-simulated from $1,000 at 1% risk per trade."""
    out = {}
    for dirn in ("Long", "Short"):
        eq = start_equity
        tot_r = 0.0
        n = wins = 0
        for tr, o, r in picked:
            if tr["direction"] != dirn:
                continue
            n += 1
            tot_r += r
            if o == "TP":
                wins += 1
            eq += r * 0.01 * eq
        out[dirn] = {"n": n, "wins": wins,
                     "win_rate": (wins / n * 100) if n else 0.0,
                     "r": tot_r, "final": eq}
    return out


if SHOW_EXTRA_TABS:  # hidden tab — set SHOW_EXTRA_TABS=True near top to re-enable
    with tabs[6]:
        st.header(t("📊 Backtesting — App အကြံပြုချက် vs စျေးကွက်", "📊 Backtesting — App suggestion vs Market"))
        st.write(t("Tab 3 ရဲ့ PA Checklist အတိုင်း အရင်ရက်တွေမှာ ဘယ် Setup တွေ ထွက်ခဲ့လဲ၊ စျေးကွက်က တကယ် ဘယ်လို သွားခဲ့လဲ၊ Discipline လိုက်နာရင် ဘယ်လို Result ရမလဲ — သမိုင်းနဲ့ စမ်းသပ်ပြထားတာပါ။",
                   "What setups did Tab 3's PA checklist flag on past days, what did the market actually do, and what result would discipline have given — tested on history."))
        st.error(t("⚠️ Discipline မရှိရင် ရှုံးမယ် — ဒါက အမြဲ သတိထားရမယ့် အချက်",
                   "⚠️ No discipline = losing — always remember this"))
        st.write(t("• အရှုံးခံပြီး **Revenge Trade** လုပ်ရင် အရှုံးပိုကြီးသွားမယ်\n• **Stop Loss ရွှေ့ရင်** အရှုံး 1% ကနေ 2% ဖြစ်သွားမယ် — အရှုံးများလာရင် Account ကုန်သွားမယ်\n• **Overtrading** (တစ်နေ့ Trade အများကြီး) လုပ်ရင် Fee + အမှား များမယ်\n• **Signal အကုန်ဝင်ရင်** (Checklist မပြည့်တာတွေပါ) အရှုံး Trade များလာမယ်\n• Discipline ဆိုတာ — Checklist ပြည့်တဲ့ Setup ပဲ ဝင်၊ Risk 1% / Profit 2% (R:R 1:2), တစ်နေ့ 1 Trade, SL ဘယ်တော့မှ မရွှေ့",
                   "• **Revenge trading** after a loss makes losses bigger\n• **Moving your stop-loss** turns a 1% loss into a 2% loss — enough of those and the account is gone\n• **Overtrading** (many trades a day) piles up fees and mistakes\n• **Taking every signal** (including incomplete checklists) adds losing trades\n• Discipline means — only complete-checklist setups, Risk 1% / Profit 2% (R:R 1:2), 1 trade a day, never move the SL"))
        bt_scope = st.radio(t("ဘယ် Pair တွေ စမ်းမလဲ", "Which pairs to test"),
                            [t("11 Default Pairs", "11 Default Pairs"),
                             t("Whitelist Pairs", "Whitelist Pairs"),
                             t("All 86 Pairs", "All 86 Pairs")],
                            horizontal=True, key="bt_scope")
        if bt_scope.startswith("11"):
            bt_pairs = list(DEFAULT_PAIRS)
        elif bt_scope.startswith("Whitelist"):
            wl, _ = load_whitelist()
            bt_pairs = list(wl) if wl else list(DEFAULT_PAIRS)
        else:
            bt_pairs = list(ALL_PAIRS + FX_PAIRS)
        bt_days = st.radio(t("ဘယ်နှရက် ပြန်စမ်းမလဲ", "How many days back to test"),
                           [14, 30, 180],
                           format_func=lambda d: t("6 လ", "6 months") if d == 180 else t(f"{d} ရက်", f"{d} days"),
                           horizontal=True, key="bt_days")
        bt_entry = st.radio(t("Entry ဘယ်လိုဝင်မလဲ", "How to enter"),
                            [t("Close မှာ Market (အပိတ်ဈေး)", "Market at close"),
                             t("Limit 50% (Candle ထက်ဝက်)", "Limit 50% (half candle)")],
                            horizontal=True, key="bt_entry")
        bt_entry_mode = "limit" if bt_entry.startswith("Limit") else "close"
        bt_score = st.radio(t("Complete Setup — ဘယ်နှမှတ်ပြည့်မှ ယူမလဲ", "Complete setup — minimum score"),
                            [t("5/7", "5/7"), t("6/7", "6/7"), t("7/7", "7/7")],
                            horizontal=True, key="bt_score")
        bt_min_score = 7 if bt_score.startswith("7") else 6 if bt_score.startswith("6") else 5
        if bt_scope.startswith("All"):
            st.caption(t("All 86 Pairs စမ်းရင် ၁–၂ မိနစ်လောက် ကြာနိုင်ပါတယ် — 6 လ ဆို ပိုကြာနိုင်ပါတယ်။ နောက်အကြိမ်တွေက Cache ထဲက မြန်မြန်ရမယ်။",
                         "Testing all 86 pairs can take 1–2 minutes the first time — longer for 6 months. Later runs are fast from cache."))
        if st.button(t("▶️ Backtest Run မယ်", "▶️ Run backtest"), key="bt_run"):
            with st.spinner(t(f"ရက် {bt_days} ရက် × Pair {len(bt_pairs)} ခု ပြန်စမ်းနေတယ်…", f"Testing {bt_days} days × {len(bt_pairs)} pairs…")):
                st.session_state["bt_trades"] = run_backtest(tuple(bt_pairs), bt_days, bt_entry_mode, bt_min_score)
                st.session_state["bt_days_saved"] = bt_days
                st.session_state["bt_entry_saved"] = bt_entry_mode
                st.session_state["bt_score_saved"] = bt_min_score
                st.session_state["bt_time"] = datetime.now(YGN).strftime("%d %b %Y, %H:%M")
        trades = st.session_state.get("bt_trades")
        if trades:
            _bt_entry_lbl = t("Limit 50%", "Limit 50%") if st.session_state.get("bt_entry_saved") == "limit" else t("Close (Market)", "Close (Market)")
            _bt_score_lbl = f"{st.session_state.get('bt_score_saved', 5)}/7"
            st.caption(t(f"စမ်းသပ်ချိန်: {st.session_state.get('bt_time', '')} (Yangon) · Signal {len(trades)} ခု တွေ့တယ် · Entry: {_bt_entry_lbl} · Complete: {_bt_score_lbl} · ဥပမာ Account $1,000 နဲ့ တွက်ထားတယ်",
                         f"Tested at: {st.session_state.get('bt_time', '')} (Yangon) · {len(trades)} signals found · Entry: {_bt_entry_lbl} · Complete: {_bt_score_lbl} · calculated on an example $1,000 account"))
            disc_curve, disc, disc_picked = simulate_backtest(trades, "disc")
            und_curve, und, und_picked = simulate_backtest(trades, "undisc")
            c1, c2 = st.columns(2)
            with c1:
                st.subheader(t("✅ Discipline လိုက်နာရင်", "✅ With discipline"))
                st.write(t(f"Trade {disc['trades']} ကြိမ် · နိုင်တာ {disc['wins']} ကြိမ် ({disc['win_rate']:.0f}%) · စုစုပေါင်း {disc['total_r']:+.2f}R",
                           f"{disc['trades']} trades · {disc['wins']} wins ({disc['win_rate']:.0f}%) · total {disc['total_r']:+.2f}R"))
                st.write(t(f"Final: **${disc['final']:,.0f}** ({disc['pnl']:+,.0f}) · Max Drawdown {disc['max_dd']:.1f}%",
                           f"Final: **${disc['final']:,.0f}** ({disc['pnl']:+,.0f}) · Max drawdown {disc['max_dd']:.1f}%"))
                st.caption(t(f"Complete Setup ({st.session_state.get('bt_score_saved', 5)}/7+) ပဲ၊ Risk 1%, Profit 2% (R:R 1:2), တစ်နေ့ 1 Trade, SL မရွှေ့",
                             f"Complete setups ({st.session_state.get('bt_score_saved', 5)}/7+) only, 1% risk, 2% profit (R:R 1:2), 1 trade a day, SL never moved"))
            with c2:
                st.subheader(t("❌ Discipline မရှိရင်", "❌ Without discipline"))
                st.write(t(f"Trade {und['trades']} ကြိမ် · နိုင်တာ {und['wins']} ကြိမ် ({und['win_rate']:.0f}%) · စုစုပေါင်း {und['total_r']:+.2f}R",
                           f"{und['trades']} trades · {und['wins']} wins ({und['win_rate']:.0f}%) · total {und['total_r']:+.2f}R"))
                st.write(t(f"Final: **${und['final']:,.0f}** ({und['pnl']:+,.0f}) · Max Drawdown {und['max_dd']:.1f}%",
                           f"Final: **${und['final']:,.0f}** ({und['pnl']:+,.0f}) · Max drawdown {und['max_dd']:.1f}%"))
                st.caption(t("Signal အကုန်ဝင်၊ တစ်နေ့ 3 Trade အထိ၊ Risk 1%, Profit 2%, SL 2% ထိ ရွှေ့ (အရှုံး 2R ဖြစ်သွားတယ်)",
                             "Every signal taken, up to 3 trades a day, 1% risk, 2% profit, SL widened to 2% (a loss becomes −2R)"))
            st.subheader(t("📊 Long vs Short — ဘယ်ဘက်က ရှုံးနေလဲ", "📊 Long vs Short — which side is losing"))
            disc_split = _dir_split(disc_picked)
            und_split = _dir_split(und_picked)
            split_rows = []
            for label, split in [(t("✅ Discipline", "✅ With discipline"), disc_split),
                                 (t("❌ Discipline မရှိ", "❌ No discipline"), und_split)]:
                for dirn in ("Long", "Short"):
                    s = split[dirn]
                    split_rows.append({t("လမ်းကြောင်း", "Path"): label,
                                       t("ဘက်", "Side"): dirn,
                                       t("Trade", "Trades"): s["n"],
                                       t("နိုင်", "Wins"): f"{s['wins']} ({s['win_rate']:.0f}%)",
                                       t("စုစုပေါင်း R", "Total R"): f"{s['r']:+.2f}",
                                       t("နောက်ဆုံး $", "Final $"): f"${s['final']:,.0f}"})
            st.dataframe(pd.DataFrame(split_rows), hide_index=True, use_container_width=True)
            _dl, _ds = disc_split["Long"], disc_split["Short"]
            if _dl["r"] != _ds["r"]:
                _worse = "Long" if _dl["r"] < _ds["r"] else "Short"
                st.info(t(f"Discipline လမ်းကြောင်းမှာ ဒီကာလမှာ {_worse} ဘက်က ပိုရှုံးတယ် — Long {_dl['r']:+.2f}R, Short {_ds['r']:+.2f}R။ Trend Bias နဲ့ ဆန့်ကျင်တဲ့ Setup ဆို Tab 3 မှာ ⚠️ သတိပေးစာ ပြထားတယ်။",
                          f"On the disciplined path this period the {_worse} side lost more — Long {_dl['r']:+.2f}R, Short {_ds['r']:+.2f}R. Tab 3 shows a ⚠️ warning on setups against the trend bias."))
            st.subheader(t("📈 Account က ဘယ်လို ပြောင်းသွားလဲ (ဥပမာ $1,000)", "📈 How the account moved (example $1,000)"))
            max_len = max(len(disc_curve), len(und_curve))
            chart_df = pd.DataFrame({
                t("Discipline ရှိ", "With discipline"): disc_curve + [None] * (max_len - len(disc_curve)),
                t("Discipline မရှိ", "No discipline"): und_curve + [None] * (max_len - len(und_curve)),
            })
            st.line_chart(chart_df)
            st.subheader(t("📋 Discipline လမ်းကြောင်း Trade မှတ်တမ်း", "📋 Disciplined-path trade log"))
            st.write(t("App က အကြံပြုခဲ့တဲ့ Setup (Complete Setup, Risk 1% / Profit 2%) နဲ့ စျေးကွက် တကယ် ဖြစ်သွားတာ — TP ထိရင် အစိမ်း၊ SL ထိရင် အနီ၊ 10 ရက်အတွင်း ဘယ်မှမထိရင် Open (မရေတွက်ဘူး)။",
                       "The setups the app suggested (complete setups, Risk 1% / Profit 2%) and what the market actually did — TP hit is green, SL hit is red, neither within 10 days is Open (not counted)."))
            disc_rows = []
            by_day = {}
            for tr in trades:
                by_day.setdefault(tr["ts"], []).append(tr)
            for ts in sorted(by_day):
                day = sorted(by_day[ts], key=lambda x: (-x["score"], -(x["rr"] or 0)))
                for tr in [x for x in day if x["complete"]][:1]:
                    if tr["outcome"] in ("Open", "No Fill"):
                        continue
                    disc_rows.append({
                        t("ရက်", "Date"): tr["date"], "Pair": tr["pair"],
                        t("ဘက်", "Side"): "Long" if tr["direction"] == "Long" else "Short",
                        "Score": f"{tr['score']}/7",
                        t("Entry", "Entry"): fmt_p(tr["entry"]),
                        t("Fill", "Fill"): f"{tr['fill']} Candle" if tr.get("fill") else "—",
                        t("SL Ref", "SL Ref"): fmt_p(tr["sl"]),
                        t("TP1 Ref", "TP1 Ref"): fmt_p(tr["tp"]),
                        "R:R": f"1:{tr['rr']:.2f}",
                        t("စျေးကွက်", "Market"): "✅ TP" if tr["outcome"] == "TP" else "❌ SL",
                        "R": f"{tr['r']:+.2f}",
                    })
            if disc_rows:
                st.dataframe(pd.DataFrame(disc_rows), hide_index=True, use_container_width=True)
            else:
                st.info(t("Discipline လမ်းကြောင်းမှာ ရေတွက်စရာ Trade မရှိသေးဘူး (Complete Setup မတွေ့တာ ဒါမှမဟုတ် Open ချည်းပဲ)။",
                          "No completed trades on the disciplined path yet (no complete setup found, or all still open)."))
            st.subheader(t("📋 Pair အလိုက် အကျဉ်းချုပ် (Discipline လမ်းကြောင်း)", "📋 Per-pair summary (disciplined path)"))
            per_pair = {}
            for row in disc_rows:
                p = per_pair.setdefault(row["Pair"], {"trades": 0, "wins": 0, "r": 0.0})
                p["trades"] += 1
                if row[t("စျေးကွက်", "Market")] == "✅ TP":
                    p["wins"] += 1
                p["r"] += float(row["R"])
            if per_pair:
                st.dataframe(pd.DataFrame([{"Pair": k, t("Trade", "Trades"): v["trades"],
                                            t("နိုင်", "Wins"): v["wins"],
                                            t("စုစုပေါင်း R", "Total R"): f"{v['r']:+.2f}"}
                                           for k, v in sorted(per_pair.items(), key=lambda kv: -kv[1]["r"])]),
                             hide_index=True, use_container_width=True)
        elif "bt_trades" in st.session_state and trades is None:
            st.info(t("Signal တစ်ခုမှ မတွေ့ဘူး — Pair Scope ဒါမှမဟုတ် ရက်အရေအတွက် ပြောင်းပြီး ပြန်စမ်းကြည့်ပါ။",
                      "No signals found — try a different pair scope or day count."))
        st.caption(t("နည်းလမ်း: Signal က D1 ပိတ်ချိန် (06:30 Yangon) မှာ Tab 3 Checklist အတိုင်း စစ်တယ်။ Entry Mode ၂ မျိုး ရှိတယ် — Close (Market): Signal ထွက်တဲ့ H4 Close ဈေးနဲ့ ဝင်။ Limit 50%: Signal Candle ရဲ့ Range ထက်ဝက် ပြန်ဆုတ်တဲ့ဈေးမှာ Limit ထား (Long = Close − Range/2, Short = Close + Range/2)၊ 24 နာရီ (6 × 4H Candle) အတွင်း မထိရင် Order Cancel (No Fill — မရေတွက်)၊ Fill ဖြစ်မှ SL 1% / TP 2% စတွက်တယ်။ SL = Entry ရဲ့ 1% အောက်/အထက်၊ TP = Entry ရဲ့ 2% အပေါ်/အောက် — Risk 1% / Profit 2% (R:R 1:2) အတိအကျ။ စျေးကွက် ရလဒ်က နောက် 10 ရက် (60 × 4H Candle) အတွင်း TP / SL ထိမထိ စစ်တယ်။ TP နဲ့ SL နှစ်ခုလုံး တစ်ကင်ဒယ်ထဲ ထိရင် SL ထိတယ်လို့ ယူဆတယ် (conservative)။ Long vs Short ခွဲပြထားတယ် — ဘယ်ဘက်က ရှုံးနေလဲ ကြည့်လို့ရတယ်။ D1 Trend Bias (MA200 + Slope) နဲ့ ဆန့်ကျင်တဲ့ Setup ဆို Tab 3 မှာ ⚠️ သတိပေးစာ ပြတယ်။ Fee / Funding / Slippage မပါဘူး — တကယ့် Result က ဒီထက် နည်းနည်း ဆိုးနိုင်တယ်။ သမိုင်း Result က အနာဂတ်ကို အာမမခံဘူး။ Forex Pair တွေက 4H data 60 ရက်ပဲ ရလို့ 6 လ စမ်းရင် သူတို့ရဲ့ နောက် 60 ရက်ပိုင်းပဲ ပါမယ်။",
                    "Method: signals are checked at the D1 close (06:30 Yangon) with the Tab 3 checklist. Two entry modes — Close (Market): enter at the H4 close when the signal appears. Limit 50%: place a limit at half the signal candle's range back from the close (Long = close − range/2, Short = close + range/2); if price doesn't touch it within 24 hours (6 × 4H candles) the order is cancelled (No Fill — not counted), and SL 1% / TP 2% are measured from the fill. SL = 1% below/above entry, TP = 2% above/below entry — exactly Risk 1% / Profit 2% (R:R 1:2). The market result is whether TP or SL was hit within the next 10 days (60 × 4H candles). If one candle touches both TP and SL, SL counts as hit (conservative). Long and Short are shown separately, so you can see which side is losing. Tab 3 shows a ⚠️ warning on setups against the D1 trend bias (MA200 + slope). Fees, funding and slippage are excluded — real results would be slightly worse. Past results never guarantee the future. Forex pairs only have 60 days of 4H history, so a 6-month test covers only their last 60 days."))


# ============================================================
# Dark UI redesign (2026-12-29) + Settings list menu
# Presentation-only layer appended after the app logic above:
# no trading, data, tab or calculation code is changed.
# Dark theme, yellow accent #F0B90B, clean cards, modern type.
# ============================================================
from urllib.parse import quote as _bn_quote

_BN_VERSION = "2026.12.29-theme-tz-sdb"
_BN_ACCENT = "#F0B90B"

with st.sidebar:
    st.divider()
    st.subheader(t("⚙️ ဆက်တင်များ", "⚙️ Settings"))
    _row = st.columns([3, 2]); _row[0].markdown("🌗 **Theme**"); _dark = _row[1].toggle("Dark", value=True, key="bn_dark_toggle"); _bn_theme = "Dark" if _dark else "Light"; st.caption("Dark" if _dark else "Light"); st.divider(); _row = st.columns([3, 2]); _row[0].markdown("🕐 **Timezone**"); _row[1].selectbox("Timezone", ["Asia/Yangon", "UTC", "Asia/Bangkok", "Asia/Singapore", "Asia/Tokyo", "Asia/Dubai", "Europe/London", "America/New_York", "America/Los_Angeles", "Australia/Sydney"], index=0, key="clock_timezone", label_visibility="collapsed"); st.caption(st.session_state.get("clock_timezone", "Asia/Yangon")); st.divider(); _row = st.columns([3, 2]); _row[0].markdown("🔄 **Auto Refresh**"); _row[1].toggle("Auto refresh", value=False, key="bn_auto_refresh", label_visibility="collapsed")

_BN_THEMES = {
    "Dark": {"bg": "#0B0E11", "panel": "#12161C", "card": "#1E2329", "card2": "#181D23", "border": "#2B3139", "text": "#FFFFFF", "muted": "#FFFFFF"},
    "Midnight": {"bg": "#070B14", "panel": "#0B1220", "card": "#121C2E", "card2": "#0E1626", "border": "#22314D", "text": "#FFFFFF", "muted": "#FFFFFF"},
    "Light": {"bg": "#F5F5F5", "panel": "#FFFFFF", "card": "#FFFFFF", "card2": "#FAFAFA", "border": "#EAECEF", "text": "#000000", "muted": "#000000"},
}
_bn_c = _BN_THEMES.get(_bn_theme, _BN_THEMES["Dark"])
_BN_CSS = """<style>
:root{--bn-accent:#F0B90B;--bn-green:#0ECB81;--bn-red:#F6465D}
html,body,[class*="css"]{font-family:Inter,"Segoe UI",Roboto,Arial,sans-serif!important}
.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"],.main{background:__BG__!important;color:__TEXT__!important} [data-testid="stMarkdownContainer"],[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li,[data-testid="stWidgetLabel"],label{color:__TEXT__!important} section[data-testid="stSidebar"],[data-testid="stSidebarContent"]{background:__PANEL__!important;color:__TEXT__!important} iframe{background:transparent!important}
[data-testid="stHeader"]{background:transparent!important}
.block-container{max-width:1440px;padding-top:1.2rem;padding-bottom:3rem}
section[data-testid="stSidebar"]{background:__PANEL__!important;border-right:1px solid __BORDER__}
section[data-testid="stSidebar"] *{color:__TEXT__}
.stApp h1{background:linear-gradient(120deg,__CARD__,__CARD2__);border:1px solid __BORDER__;border-left:6px solid #F0B90B;border-radius:16px;padding:20px 24px;margin-bottom:14px;font-size:2rem!important;font-weight:800!important;letter-spacing:-.02em;color:__TEXT__!important}
.stApp h2,.stApp h3{color:__TEXT__!important;font-weight:700!important}
.stApp p,.stApp li,.stApp label{color:__TEXT__}
[data-testid="stCaptionContainer"],.stApp small{color:__MUTED__!important}
.stApp a{color:#F0B90B!important;text-decoration:none}
.stApp a:hover{text-decoration:underline} .stApp,.stApp p,.stApp li,.stApp label,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp h5,.stApp h6,.stApp small,[data-testid="stMarkdownContainer"],[data-testid="stCaptionContainer"],[data-testid="stMetricLabel"],[data-testid="stMetricValue"],[data-testid="stExpander"] summary,[data-testid="stTabs"] button,[data-testid="stTable"] th,[data-testid="stTable"] td,section[data-testid="stSidebar"] *,[data-baseweb="popover"] *,[role="listbox"] *{color:__TEXT__!important} .stApp a{color:__TEXT__!important;text-decoration:underline} .stApp input,.stApp textarea,.stApp select{color:__TEXT__!important;-webkit-text-fill-color:__TEXT__!important} .stApp input::placeholder,.stApp textarea::placeholder{color:__TEXT__!important;opacity:1} [data-baseweb="popover"],[data-baseweb="popover"] ul,[role="listbox"]{background:__PANEL__!important}
.stApp hr{border-color:__BORDER__!important}
[data-testid="stMetric"],[data-testid="stExpander"],[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stForm"]{background:__CARD__!important;border:1px solid __BORDER__!important;border-radius:14px!important;padding:14px 16px!important;box-shadow:0 8px 24px rgba(0,0,0,.18)}
[data-testid="stMetricLabel"]{color:__MUTED__!important;font-weight:600}
[data-testid="stMetricValue"]{color:__TEXT__!important;font-weight:800}
[data-testid="stTabs"] [role="tablist"]{background:__CARD__;border:1px solid __BORDER__;border-radius:12px;padding:6px;gap:4px;flex-wrap:wrap}
[data-testid="stTabs"] button[role="tab"]{border-radius:8px!important;color:__MUTED__!important;font-weight:600;padding:8px 14px!important;border:none!important}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"]{background:#F0B90B!important;color:#181A20!important}
[data-testid="stTabs"] [data-baseweb="tab-highlight"]{display:none}
.stButton>button,.stDownloadButton>button,[data-testid="stLinkButton"] a{border-radius:8px!important;font-weight:700!important;border:1px solid __BORDER__!important;background:__CARD__!important;color:__TEXT__!important;transition:filter .15s ease}
.stButton>button:hover,.stDownloadButton>button:hover,[data-testid="stLinkButton"] a:hover{border-color:#F0B90B!important;color:#F0B90B!important;filter:brightness(1.08)}
.stButton>button[kind="primary"],.stFormSubmitButton>button{background:#F0B90B!important;color:#181A20!important;border-color:#F0B90B!important}
.stTextInput input,.stNumberInput input,.stTextArea textarea,[data-baseweb="select"]>div,[data-baseweb="input"]{background:__CARD__!important;color:__TEXT__!important;border:1px solid __BORDER__!important;border-radius:8px!important}
.stTextInput input:focus,.stNumberInput input:focus,.stTextArea textarea:focus{border-color:#F0B90B!important;box-shadow:0 0 0 1px #F0B90B!important}
[data-baseweb="popover"] ul,[role="listbox"]{background:__CARD__!important;color:__TEXT__!important}
input[type="checkbox"],input[type="radio"]{accent-color:#F0B90B}
[data-testid="stSlider"] [role="slider"]{background:#F0B90B!important}
[data-testid="stDataFrame"],[data-testid="stTable"]{border:1px solid __BORDER__;border-radius:12px;overflow:hidden;background:__CARD__}
[data-testid="stAlert"]{border-radius:12px!important;border:1px solid __BORDER__!important}
[data-testid="stProgress"]>div>div{background:#F0B90B!important}
::-webkit-scrollbar{width:10px;height:10px}::-webkit-scrollbar-thumb{background:__BORDER__;border-radius:8px}::-webkit-scrollbar-thumb:hover{background:#F0B90B}
@media(max-width:640px){.block-container{padding-left:1rem;padding-right:1rem}.stApp h1{font-size:1.45rem!important;padding:16px;border-radius:12px}}
</style>"""
for _bn_key, _bn_val in (("__BG__", _bn_c["bg"]), ("__PANEL__", _bn_c["panel"]), ("__CARD2__", _bn_c["card2"]), ("__CARD__", _bn_c["card"]), ("__BORDER__", _bn_c["border"]), ("__TEXT__", _bn_c["text"]), ("__MUTED__", _bn_c["muted"])):
    _BN_CSS = _BN_CSS.replace(_bn_key, _bn_val)
st.markdown(_BN_CSS, unsafe_allow_html=True)
