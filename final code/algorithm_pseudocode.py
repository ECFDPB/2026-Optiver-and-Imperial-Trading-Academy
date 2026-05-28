"""
=============================================================================
MARKET MAKING ALGORITHM — PSEUDOCODE
Optiver & Imperial College Trading Academy 2026
=============================================================================

This file describes the architecture of our winning market making algorithm
in pseudocode. The actual implementation is proprietary.

The algorithm simultaneously market-makes across 20+ instruments including
stock options, stock futures, index options, an index-tracking ETF, and
individual equities, while managing portfolio-level delta risk in real time.

=============================================================================
"""


# ─── CONFIGURATION ────────────────────────────────────────────────────────────

"""
Key parameters (calibrated via coordinate-descent parameter sweep):

    MIN_INTERVAL        = time between quote updates per instrument
    P_LIMIT             = maximum position per instrument (controls order sizing)
    DELTA_HARD_LIMIT    = portfolio delta threshold beyond which directional orders are blocked
    CIRCUIT_BREAKER_PCT = maximum allowed deviation between market price and theoretical price
    ASML_VOLATILITY     = annualised volatility for ASML options (given by exchange)
    INDEX_VOLATILITY    = annualised volatility for OB5X index options (given by exchange)
"""


# ─── PRICING ENGINE ───────────────────────────────────────────────────────────

"""
FUNCTION get_volume_weighted_average_price(instrument):
    Retrieve full order book for instrument
    Compute VWAP across all bid levels and all ask levels separately
    Return combined VWAP weighted by total volume on each side

FUNCTION compute_option_theoretical_value(expiry, strike, kind, spot, volatility):
    Compute time-to-expiry in years
    Apply Black-Scholes formula:
        If CALL: S·N(d1) - K·e^(-rT)·N(d2)
        If PUT:  K·e^(-rT)·N(-d2) - S·N(-d1)
    Return theoretical fair value

FUNCTION compute_future_theoretical_value(future, spot):
    Compute time-to-expiry in years
    Apply no-arbitrage carry pricing: F = S · e^(r·T)
    Return theoretical fair value

FUNCTION compute_index_value_from_futures(all_index_futures):
    For each index future with available market data:
        Derive implied index value: X = F / e^(r·T)
        Assign weight = 1 / time_to_expiry  (nearer futures weighted higher)
    Return weighted average of all implied index values
    (This multi-source approach is more robust than relying on a single future)

FUNCTION compute_etf_fair_value(index_value):
    Apply ETF NAV formula: V = Cash_Component + Multiplier × Index_Value
    Return fair ETF price
"""


# ─── DELTA / RISK CALCULATION ─────────────────────────────────────────────────

"""
FUNCTION calculate_portfolio_delta(underlying, spot, options, futures, volatility):
    total_delta = current stock position
    For each option on this underlying:
        Compute option delta via Black-Scholes (N(d1) for calls, N(d1)-1 for puts)
        total_delta += position × option_delta
    For each future on this underlying:
        total_delta += position × 1.0  (futures have delta = 1)
    Return total_delta

    This gives us the portfolio's sensitivity to a $1 move in the underlying.
    Our goal is to keep this close to zero (delta-neutral).
"""


# ─── QUOTING ENGINE (DERIVATIVES) ────────────────────────────────────────────

"""
FUNCTION place_derivative_quotes(instrument, theoretical_price, portfolio_delta, volatility):

    STEP 1: CANCEL STALE ORDERS
        Delete all outstanding orders for this instrument

    STEP 2: RETRIEVE MARKET STATE
        Get volume-weighted best ask and best bid from order book
        If no book available → exit (cannot quote without reference)

    STEP 3: CIRCUIT BREAKER
        If |market_ask - theoretical_price| / theoretical_price > threshold → exit
        If |theoretical_price - market_bid| / theoretical_price > threshold → exit
        (Protects against quoting on stale/manipulated books at session start)

    STEP 4: COMPUTE QUOTE PRICES
        my_ask = average(market_ask, theoretical_price), rounded down to tick
        my_bid = average(market_bid, theoretical_price), rounded up to tick
        (Anchoring to both market and theory balances responsiveness with accuracy)

    STEP 5: DELTA-AWARE INVENTORY SKEW
        Normalise portfolio delta to [0, 1] range:
            d = clamp((delta + LIMIT) / (2 × LIMIT), 0, 1)
        Flip direction based on instrument type:
            Futures/ETF: d = 1 - d  (positive delta → want to sell)
            Call options: d = 1 - d  (positive delta → want to sell calls)
            Put options: unchanged  (positive delta → want to buy puts)
        
        d ≈ 1 means "strongly want to buy this instrument"
        d ≈ 0 means "strongly want to sell this instrument"

    STEP 6: CONFIDENCE-BASED SIZING
        Compute ask confidence:
            c_ask = clamp(price_deviation × amplifier × (1 - d), 0, 1)
        Compute bid confidence:
            c_bid = clamp(price_deviation × amplifier × d, 0, 1)
        
        Where price_deviation = (market_price - theo_price) / theo_price
        This means: larger mispricing + stronger delta signal → larger order size

    STEP 7: POSITION-AWARE VOLUME LIMITS
        max_ask_volume = c_ask × (position_limit + current_position)
        max_bid_volume = c_bid × (position_limit - current_position)
        (Naturally reduces buying when long, reduces selling when short)

    STEP 8: HARD DELTA LIMIT (RISK GATE)
        Determine instrument's delta-per-unit:
            Futures/ETF → 1.0
            Options → compute via Black-Scholes
        If portfolio_delta > HARD_LIMIT and instrument has positive delta:
            Block all buy orders (would increase delta further)
        If portfolio_delta < -HARD_LIMIT and instrument has negative delta:
            Block all buy orders
        (Mirror logic for sell side)
        
        This prevents the portfolio from exceeding exchange-imposed risk limits
        and avoids forced liquidation penalties (2% premium on fair value).

    STEP 9: SUBMIT ORDERS
        If ask_price > bid_price (valid spread):
            Submit limit sell order at my_ask for max_ask_volume
            Submit limit buy order at my_bid for max_bid_volume
"""


# ─── QUOTING ENGINE (PURE STOCKS) ────────────────────────────────────────────

"""
FUNCTION place_stock_quotes(instrument, position_limit):

    For instruments without derivatives (NVDA, TSLA, AAPL), we cannot compute
    a Black-Scholes theoretical price. Instead:

    STEP 1: Cancel stale orders
    STEP 2: Compute fair price as midpoint of volume-weighted book
    STEP 3: Circuit breaker on abnormally wide spreads (>10%)
    STEP 4: Position-based sizing:
        - When long: increase sell volume, decrease buy volume
        - When short: increase buy volume, decrease sell volume
        - Linear interpolation based on position / limit ratio
    STEP 5: Submit limit orders
    
    This is a simpler strategy that profits from the bid-ask spread
    while maintaining inventory close to zero.
"""


# ─── DUAL LISTING ARBITRAGE ──────────────────────────────────────────────────

"""
FUNCTION active_trade():

    For each dual-listed pair (e.g., ASML / ASML_DUAL, SAP / SAP_DUAL):

    STEP 1: Retrieve top-of-book for both venues
    STEP 2: Check for crossed markets:
        If base_bid > dual_ask:
            → Buy on dual venue, sell on base venue (risk-free profit)
            → Use IOC (Immediate-Or-Cancel) orders for atomic execution
            → Volume = min(available liquidity, position limits)
        If dual_bid > base_ask:
            → Buy on base venue, sell on dual venue
    
    This captures price discrepancies between identical instruments
    listed on different venues. Profit is locked in at execution time
    with zero market risk.
"""


# ─── MAIN TRADING LOOP ───────────────────────────────────────────────────────

"""
FUNCTION main():

    Connect to exchange
    Load all tradeable instruments and classify by type

    LOOP FOREVER:

        ┌─ PHASE 1: ARBITRAGE (no delay)
        │   Execute dual-listing arbitrage on all available pairs
        │   (Fast path: IOC orders, no sleep between checks)
        │
        ├─ PHASE 2: ASML OPTIONS
        │   For each ASML option (6 instruments: 3 strikes × calls/puts):
        │       Fetch ASML spot price via VWAP
        │       Compute portfolio delta across all ASML derivatives
        │       Compute Black-Scholes theoretical value
        │       Place delta-aware quotes with risk controls
        │       Wait MIN_INTERVAL before next instrument
        │
        ├─ PHASE 3: ASML FUTURES
        │   For each ASML future (3 expiries):
        │       Fetch ASML spot, compute delta, compute carry-based theo
        │       Place delta-aware quotes with risk controls
        │       Wait MIN_INTERVAL
        │
        ├─ PHASE 4: INDEX OPTIONS
        │   For each OB5X index option (6 instruments):
        │       Derive index value from multiple futures (weighted average)
        │       Compute index portfolio delta
        │       Compute Black-Scholes theoretical value
        │       Place delta-aware quotes with risk controls
        │       Wait MIN_INTERVAL
        │
        ├─ PHASE 5: INDEX ETF
        │   Derive index value, compute ETF fair value via NAV formula
        │   Place delta-aware quotes with risk controls
        │   Wait MIN_INTERVAL
        │
        └─ PHASE 6: STOCK MARKET MAKING
            For each pure stock (NVDA, TSLA, AAPL):
                Place position-aware quotes using mid-price anchoring
                Wait MIN_INTERVAL

    Each full loop iteration processes ~19 instruments in ~5 seconds.
    The algorithm runs continuously, updating all quotes every cycle.
"""


# ─── PARAMETER OPTIMISATION ───────────────────────────────────────────────────

"""
Parameters were calibrated using a coordinate-descent optimisation framework:

    1. Define search space for (P_LIMIT, MIN_INTERVAL)
    2. For each parameter combination:
        - Run the algorithm for a fixed duration (3-5 minutes)
        - Record net PnL (inclusive of any risk-limit penalties)
    3. Select the combination maximising PnL per second
    4. Iterate until convergence

This approach accounts for the trade-off between:
    - Larger P_LIMIT → more volume → more gross profit, but higher delta risk
    - Smaller MIN_INTERVAL → faster quote updates → less stale risk, but more API calls
    - The 2% penalty for breaching exchange delta limits

Final calibrated parameters achieved 4,500+ PnL in the 10-minute competition.
"""
