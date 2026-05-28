# 🥇 Optiver & Imperial Trading Academy 2026 — 1st Place

After a month of intensive training, 16-hour lectures, and countless lines of code, I completed the **Optiver & Imperial College London Trading Academy** and placed **1st in the final quantitative algorithmic trading competition** out of 80 participants, together with my teammates Hiten Umarnani and Royce De Asis. We have been invited to visit Optiver's London headquarters.

![Certificate](photo/certificate.jpg)

---

## 📚 What I Learned

Under Robbert Pullen's guidance, the academy gave me a structured introduction to how systematic market makers price, quote, hedge, and manage risk across related instruments. We moved from core market microstructure concepts — such as order book dynamics, liquidity provision, execution priority, and order types — to cross-asset pricing relationships in the index complex, including:

- Dual listings and cross-venue arbitrage
- Stock–future carry pricing
- ETF–future valuation (NAV, multiplier, cash component)
- Black-Scholes option pricing and delta hedging
- Index construction and capitalization-weighted valuation

What stood out most was the way these concepts were framed not as isolated theories, but as components of a coherent market-making framework.

---

## 💻 Algorithm Architecture

For the final competition, we translated these ideas into a live trading algorithm and refined it through repeated testing and debugging on Optibook.

The core architecture of our final algorithm combines:

1. **Black-Scholes theoretical pricing** for options and **no-arbitrage carry pricing** for futures, anchored against volume-weighted order book data

2. **A delta-aware quoting engine** that dynamically adjusts bid/ask volumes based on real-time portfolio Greeks, with a normalised inventory skew parameter mapping total delta exposure to order sizing

3. **A multi-source index valuation model** using inverse-time-to-expiry weighted futures prices to derive robust index fair values for ETF and index option pricing

4. **Circuit breakers** that halt quoting when market prices deviate beyond calibrated thresholds from theoretical values, protecting against stale or manipulated order books at session boundaries

5. **Hard per-underlying delta limits** that block directional orders before exchange-imposed risk limits are breached, avoiding forced liquidation penalties

6. **Dual-listing statistical arbitrage** using IOC orders to capture cross-venue mispricings

7. **Pure stock market making** on additional equities with position-based inventory control

> See [`final code/algorithm_pseudocode.py`](final%20code/algorithm_pseudocode.py) for a detailed pseudocode description of the full algorithm. The actual implementation is proprietary.

---

## 🎯 Result

After many iterations, this approach proved highly effective: in the final 10-minute competition, our algorithm generated **4,500+ PnL**, securing **1st place**.

![Optibook Trading Interface](photo/optibook1.png)

![Optibook Leaderboard](photo/optibook2.png)

---

## 📂 Repository Structure

```
├── dual_listing/          # Dual listing trading challenge materials
├── ETF/                   # ETF-Future quoting strategy materials
├── option/                # Options market making materials
├── overview/              # Optibook guide, reference, and strategy overview
├── photo/                 # Certificate, screenshots, and merch
└── final code/
    ├── algorithm_pseudocode.py   # Full algorithm in English pseudocode
    ├── black_scholes.py          # Black-Scholes pricing library
    ├── libs.py                   # Utility functions (time-to-expiry)
    └── code_snippets.ipynb       # Exploratory code snippets
```

---

## 📝 Reflection

More than the result itself, this experience was valuable because it allowed me to connect theory with implementation. It was my first opportunity to study market making in a structured way, and then immediately test ideas in a live simulated exchange environment by building and improving trading algorithms in real time. That combination of quantitative reasoning, engineering, and rapid experimentation made the academy a genuinely rare learning experience.

Grateful to Optiver and Imperial College London for this opportunity — and to my teammates for the collaboration throughout the competition.

![Merch](photo/merch.jpeg)
