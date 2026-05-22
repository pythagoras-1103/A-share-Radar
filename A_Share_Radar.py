"""
A-Share Radar: Personal Trading Discipline Assistant

Project Purpose:
This program helps beginner investors review basic A-share indicators and
build better trading discipline. It calculates simple market indicators,
checks the user's trading style, and prints a readable discipline report.

Main Features:
1. Fetch historical A-share data with BaoStock when the library is available.
2. Provide manual input and sample demo modes, so the program can still run
   even if online data is unavailable.
3. Calculate moving averages, recent returns, volatility, maximum drawdown,
   price position, and volume ratio.
4. Generate a discipline-based report using trend and risk scores.
5. Display the result immediately without saving personal investment data.

Advanced Python Concepts Used:
- Class and object design: StockReport stores and formats the final report.
- Exception handling: the program handles input errors and online data failures.
- External library usage: BaoStock is used when available.
- Data structures: lists store prices/volumes, dictionaries store indicators
  and report details.
- Modular design: the program is divided into many small functions.

Important Disclaimer:
This program is for educational purposes only.
It does not provide financial advice, investment advice, or direct buy/sell
recommendations.
"""

from datetime import datetime
import math
import statistics
import time


# BaoStock requires dates in YYYY-MM-DD format.
# The analysis uses historical data from 2023 to 2025.
BS_START_DATE = "2023-01-01"
BS_END_DATE = "2025-12-31"


# Try to import BaoStock. If it is not installed, the program can still run
# by using manual input or the built-in sample demo.
try:
    import baostock as bs
    BAOSTOCK_AVAILABLE = True
except ImportError:
    BAOSTOCK_AVAILABLE = False


class StockReport:
    """
    Store the final analysis results and convert them into a readable report.
    This class is one of the advanced concepts in the project. Instead of
    printing every result directly inside the analysis function, the program
    stores the results in an object and lets the object format the report.
    """

    def __init__(self, code, data_source, style, indicators, signal, reasons, risk_plan, holding):
        """
        Initialise a StockReport object with all information needed for output.
        Parameters are saved as object attributes so that to_text() can use
        them later to build the final report.
        """
        self.code = code
        self.data_source = data_source
        self.style = style
        self.indicators = indicators
        self.signal = signal
        self.reasons = reasons
        self.risk_plan = risk_plan
        self.holding = holding
        self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_text(self):
        # Convert the stored report data into a formatted multi-line string.
        lines = []
        lines.append("=" * 60)
        lines.append("A-Share Radar Report")
        lines.append("=" * 60)
        lines.append(f"Created At        : {self.created_at}")
        lines.append(f"Stock Code        : {self.code}")
        lines.append(f"Data Source       : {self.data_source}")
        lines.append(f"Data Range        : 2023-01-01 to 2025-12-31")
        lines.append(f"Trading Style     : {self.style.title()}")
        lines.append("")

        # Display the main technical indicators in a user-friendly format.
        lines.append(f"Current Close     : {format_money(self.indicators['current_close'])}")
        lines.append(f"MA5               : {format_money(self.indicators['ma5'])}")
        lines.append(f"MA20              : {format_money(self.indicators['ma20'])}")
        lines.append(f"MA60              : {format_money(self.indicators['ma60'])}")
        lines.append(f"20-Day Return     : {format_percent(self.indicators['return_20'])}")
        lines.append(f"60-Day Return     : {format_percent(self.indicators['return_60'])}")
        lines.append(f"20-Day Volatility : {self.indicators['volatility_label']} ({format_percent(self.indicators['volatility_20'])})")
        lines.append(f"60-Day Drawdown   : {format_percent(self.indicators['max_drawdown_60'])}")
        lines.append(f"Price Position    : {format_percent(self.indicators['price_position'])}")
        lines.append(f"Volume Ratio      : {format_number(self.indicators['volume_ratio'])}")
        lines.append("")

        # Only show position information if the user says they currently hold the stock.
        if self.holding:
            lines.append("Position")
            lines.append(f"Entry Price       : {format_money(self.holding['entry_price'])}")
            lines.append(f"Shares            : {self.holding['shares']}")
            lines.append(f"Floating P/L      : {format_money(self.holding['profit'])}")
            lines.append(f"Position Return   : {format_percent(self.holding['return_rate'])}")
            lines.append("")

        lines.append(f"Signal            : {self.signal}")
        lines.append("")
        lines.append("Reasons:")
        for index, reason in enumerate(self.reasons, 1):
            lines.append(f"{index}. {reason}")

        lines.append("")
        lines.append("Risk Plan:")
        for key, value in self.risk_plan.items():
            lines.append(f"{key:<18}: {value}")

        lines.append("")
        lines.append("Disclaimer:")
        lines.append("This report is for education only and is not financial advice.")
        lines.append("=" * 60)
        return "\n".join(lines)


def format_money(value):
    """
    Format a number as a price-like value with two decimal places.
    If the value is missing, return 'N/A' instead of causing an error.
    """
    if value is None:
        return "N/A"
    return f"{value:.2f}"


def format_number(value):
    """
    Format a general numeric value with two decimal places.
    This is mainly used for values such as the volume ratio.
    """
    if value is None:
        return "N/A"
    return f"{value:.2f}"


def format_percent(value):
    """
    Format a decimal return as a percentage string.
    Example: 0.052 becomes +5.20%, and -0.031 becomes -3.10%.
    """
    if value is None:
        return "N/A"
    return f"{value * 100:+.2f}%"


def read_choice(prompt, valid_choices):
    """
    Keep asking the user until they enter one of the valid choices.
    This function prevents invalid menu inputs from crashing or confusing the program.
    """
    while True:
        choice = input(prompt).strip()
        if choice in valid_choices:
            return choice
        print(f"Please enter one of: {', '.join(valid_choices)}")


def read_float(prompt):
    """
    Read a positive floating-point number from user input.
    This is used for entry price. Exception handling is used here so that
    non-numeric input will not stop the program.
    """
    while True:
        try:
            value = float(input(prompt).strip())
            if value <= 0:
                print("Please enter a positive number.")
                continue
            return value
        except ValueError:
            print("Invalid number. Please try again.")


def read_int(prompt):
    """
    Read a positive integer from user input.
    This is used for the number of shares. It avoids invalid values such as
    text, decimals, zero, or negative numbers.
    """
    while True:
        try:
            value = int(input(prompt).strip())
            if value <= 0:
                print("Please enter a positive integer.")
                continue
            return value
        except ValueError:
            print("Invalid integer. Please try again.")


def fetch_stock_data(code):
    """
    Fetch historical daily A-share data from BaoStock.
    The function tries up to three times because online data access can fail
    due to network or server issues. It returns two lists: closing prices and
    trading volumes.
    """
    if not BAOSTOCK_AVAILABLE:
        raise RuntimeError("BaoStock is not installed.")

    data = None
    last_error = None

    # Retry loop: online data may fail temporarily, so the program tries again.
    for attempt in range(1, 4):
        try:
            login_result = bs.login()
            if login_result.error_code != "0":
                raise RuntimeError(login_result.error_msg)

            # BaoStock uses exchange prefixes such as sh.600519 or sz.000001.
            query_result = bs.query_history_k_data_plus(
                convert_to_baostock_code(code),
                "date,code,open,high,low,close,volume,amount,pctChg",
                start_date=BS_START_DATE,
                end_date=BS_END_DATE,
                frequency="d",
                adjustflag="2",
            )
            if query_result.error_code != "0":
                raise RuntimeError(query_result.error_msg)

            data = query_result.get_data()
            break
        except Exception as error:
            last_error = error
            if attempt < 3:
                print(f"Attempt {attempt} failed. Retrying in 2 seconds...")
                time.sleep(2)
        finally:
            # Always log out after using BaoStock, even if the query fails.
            try:
                bs.logout()
            except Exception:
                pass

    if data is None:
        raise RuntimeError(f"BaoStock failed after 3 attempts: {last_error}")

    if data is None or len(data) == 0:
        raise RuntimeError("BaoStock returned no data.")

    # Find useful columns by name. This makes the program more flexible if
    # the data source uses slightly different column names.
    close_column = find_column(data, ["close", "Close", "收盘"])
    volume_column = find_column(data, ["volume", "Volume", "成交量"])
    if close_column is None:
        raise RuntimeError("Close price column was not found.")

    # Convert BaoStock data into normal Python lists of numbers.
    prices = [float(value) for value in data[close_column].tolist() if not is_missing(value)]
    volumes = None
    if volume_column is not None:
        volumes = [float(value) for value in data[volume_column].tolist() if not is_missing(value)]

    if len(prices) < 20:
        raise RuntimeError("Not enough price data for analysis.")

    return prices, volumes


def convert_to_baostock_code(code):
    """
    Convert a normal 6-digit A-share code into BaoStock format.
    Shanghai stocks usually start with 6 and use 'sh.'. Shenzhen stocks usually
    start with 0 or 3 and use 'sz.'. Beijing stocks often start with 4, 8, or 9
    and use 'bj.'.
    """
    if code.startswith("6"):
        return "sh." + code
    if code.startswith(("0", "3")):
        return "sz." + code
    if code.startswith(("4", "8", "9")):
        return "bj." + code
    return code


def find_column(data_frame, candidates):
    """
    Find the first matching column name from a list of possible names.
    This is useful because different data libraries may use different names,
    such as 'close', 'Close', or '收盘'.
    """
    for candidate in candidates:
        if candidate in data_frame.columns:
            return candidate
    return None


def is_missing(value):
    """
    Check whether a value is missing or cannot be converted into a number.
    The function returns True for invalid values so they can be skipped during
    price and volume list construction.
    """
    try:
        return math.isnan(float(value))
    except (TypeError, ValueError):
        return True


def get_manual_data():
    """
    Let the user manually enter closing prices separated by commas.
    This is a fallback option when BaoStock is unavailable. It keeps the program
    usable without online data.
    """
    while True:
        text = input("Enter closing prices separated by commas: ").strip()
        try:
            prices = [float(item.strip()) for item in text.split(",") if item.strip()]
        except ValueError:
            print("Invalid price list. Please use numbers separated by commas.")
            continue

        if len(prices) < 5:
            print("Please enter at least 5 prices. 20 or more is better.")
            continue

        return prices, None


def get_sample_data():
    """
    Return built-in sample price and volume data for demonstration.
    This makes the program easy for the tutor to run even if BaoStock is not
    installed or the internet connection fails during the presentation.
    """
    prices = [
        10.20, 10.35, 10.18, 10.42, 10.65, 10.70, 10.55, 10.92, 11.10, 11.05,
        11.28, 11.45, 11.30, 11.60, 11.82, 11.75, 11.95, 12.10, 12.05, 12.30,
        12.55, 12.48, 12.75, 12.90, 12.72, 13.05, 13.20, 13.10, 13.35, 13.50,
        13.25, 13.60, 13.85, 13.70, 13.95, 14.20, 14.10, 14.35, 14.60, 14.45,
        14.80, 14.95, 14.75, 15.10, 15.25, 15.05, 15.40, 15.65, 15.50, 15.85,
        16.10, 15.90, 16.30, 16.45, 16.20, 16.65, 16.85, 16.70, 17.05, 17.30,
    ]
    volumes = [
        12000, 13200, 12600, 14000, 15200, 14800, 13600, 16000, 17000, 16500,
        17200, 18000, 17800, 19000, 20500, 19800, 21000, 22500, 22000, 23500,
        24000, 23800, 25000, 26300, 25500, 27500, 28000, 27600, 29000, 30500,
        29200, 31000, 33000, 32200, 34000, 36000, 35000, 37000, 39000, 38200,
        40000, 41500, 40500, 43000, 44200, 42500, 45000, 47000, 46200, 48500,
        50000, 48800, 51000, 52500, 50500, 53500, 55000, 54200, 57000, 59000,
    ]
    return prices, volumes


def moving_average(values, days):
    """
    Calculate the moving average of the most recent number of days.
    If there are fewer values than requested, the function uses all available
    values instead of failing.
    """
    if len(values) == 0:
        return None
    window = values[-days:] if len(values) >= days else values
    return sum(window) / len(window)


def calculate_return(values, days):
    """
    Calculate the percentage return over a selected number of days.
    The formula is: (ending price - starting price) / starting price.
    """
    if len(values) < 2:
        return None
    start_index = -days - 1
    if len(values) <= days:
        start_index = 0
    start = values[start_index]
    end = values[-1]
    if start == 0:
        return None
    return (end - start) / start


def calculate_volatility(values, days):
    """
    Calculate recent volatility using the standard deviation of daily returns.
    Higher volatility means the price moves more strongly day to day, so it is
    treated as a risk factor in this project.
    """
    window = values[-days:] if len(values) >= days else values
    if len(window) < 2:
        return None

    daily_returns = []
    for index in range(1, len(window)):
        previous = window[index - 1]
        current = window[index]
        if previous != 0:
            daily_returns.append((current - previous) / previous)

    if len(daily_returns) < 2:
        return None
    return statistics.stdev(daily_returns)


def calculate_max_drawdown(values, days):
    """
    Calculate the largest percentage drop from a previous peak.
    Maximum drawdown is important because it measures downside risk, not just
    average movement. A value such as -0.20 means the price once dropped 20%
    from a previous high in the selected period.
    """
    window = values[-days:] if len(values) >= days else values
    if len(window) < 2:
        return None

    peak = window[0]
    max_drawdown = 0
    for price in window:
        if price > peak:
            peak = price
        drawdown = (price - peak) / peak
        if drawdown < max_drawdown:
            max_drawdown = drawdown
    return max_drawdown


def calculate_price_position(values):
    """
    Calculate where the current price sits within the full price range.
    The result is between 0 and 1. A value close to 1 means the current price is
    near the highest level in the data range, while a value close to 0 means it
    is near the lowest level.
    """
    low = min(values)
    high = max(values)
    current = values[-1]
    if high == low:
        return 0.5
    return (current - low) / (high - low)


def calculate_volume_ratio(volumes):
    """
    Compare recent trading volume with the 20-day average volume.
    The formula is MA5(volume) / MA20(volume). A value above 1 means recent
    volume is higher than the medium-term average.
    """
    if not volumes or len(volumes) < 5:
        return None
    short_average = moving_average(volumes, 5)
    long_average = moving_average(volumes, 20)
    if long_average is None or long_average == 0:
        return None
    return short_average / long_average


def classify_volatility(volatility):
    """
    Convert the numeric volatility value into a simple text label.
    The labels make the final report easier for beginner users to understand.
    """
    if volatility is None:
        return "N/A"
    if volatility < 0.015:
        return "Low"
    if volatility < 0.035:
        return "Medium"
    return "High"


def calculate_indicators(prices, volumes=None):
    """
    Calculate all indicators needed for the trading discipline report.
    A dictionary is returned so that each indicator can be accessed by a clear
    name, such as indicators['ma20'] or indicators['return_20'].
    """
    volatility_20 = calculate_volatility(prices, 20)
    return {
        "current_close": prices[-1],
        "ma5": moving_average(prices, 5),
        "ma20": moving_average(prices, 20),
        "ma60": moving_average(prices, 60),
        "return_20": calculate_return(prices, 20),
        "return_60": calculate_return(prices, 60),
        "volatility_20": volatility_20,
        "volatility_label": classify_volatility(volatility_20),
        "max_drawdown_60": calculate_max_drawdown(prices, 60),
        "price_position": calculate_price_position(prices),
        "volume_ratio": calculate_volume_ratio(volumes),
    }


def get_trading_style():
    """
    Ask the user to choose a trading style.
    The selected style changes the final signal logic. For example, conservative
    users receive stricter risk warnings than aggressive users.
    """
    print("\nChoose your trading style:")
    print("1. Conservative")
    print("2. Balanced")
    print("3. Aggressive")
    choice = read_choice("Your choice: ", ["1", "2", "3"])
    if choice == "1":
        return "conservative"
    if choice == "2":
        return "balanced"
    return "aggressive"


def get_holding_info(current_close):
    """
    Ask whether the user currently holds the stock and calculate position result.
    If the user has a position, the program calculates floating profit/loss and
    position return. If not, it returns None.
    """
    answer = read_choice("Do you currently hold this stock? (yes/no): ", ["yes", "no", "y", "n"])
    if answer in ["no", "n"]:
        return None

    entry_price = read_float("Entry price: ")
    shares = read_int("Number of shares: ")
    profit = (current_close - entry_price) * shares
    return_rate = (current_close - entry_price) / entry_price
    return {
        "entry_price": entry_price,
        "shares": shares,
        "profit": profit,
        "return_rate": return_rate,
    }


def generate_signal(indicators, style, holding):
    """
    Generate a discipline-based signal and explanation reasons.
    This is the core decision logic of the project. It does not make a direct
    buy/sell recommendation. Instead, it uses trend_score and risk_score to
    produce a discipline reminder such as WATCH, WAIT, or RISK WARNING.
    """
    trend_score = 0
    risk_score = 0
    reasons = []

    # Extract indicator values from the dictionary to make the later logic easier to read.
    current = indicators["current_close"]
    ma20 = indicators["ma20"]
    ma60 = indicators["ma60"]
    return_20 = indicators["return_20"]
    volatility = indicators["volatility_20"]
    drawdown = indicators["max_drawdown_60"]
    position = indicators["price_position"]
    volume_ratio = indicators["volume_ratio"]

    # Moving average structure is used as a simple trend filter.
    if current > ma20 > ma60:
        trend_score += 2
        reasons.append("Price is above MA20 and MA60, showing a positive medium-term trend.")
    elif current < ma20 < ma60:
        risk_score += 2
        reasons.append("Price is below MA20 and MA60, showing a weak trend.")
    else:
        reasons.append("Moving averages are mixed, so the trend is not clear.")

    # Recent return is used as a short-term momentum indicator.
    if return_20 is not None and return_20 > 0.03:
        trend_score += 1
        reasons.append("The 20-day return is positive, showing recent momentum.")
    elif return_20 is not None and return_20 < -0.03:
        risk_score += 1
        reasons.append("The 20-day return is negative, showing short-term pressure.")

    # High volatility increases the risk score because price movement is less stable.
    if volatility is not None and volatility > 0.035:
        risk_score += 2
        reasons.append("Recent volatility is high, so position sizing should be careful.")
    elif volatility is not None and volatility < 0.015:
        reasons.append("Recent volatility is low, which suggests a calmer price movement.")

    # Large drawdown means the stock has recently had a strong fall from a previous peak.
    if drawdown is not None and drawdown < -0.15:
        risk_score += 2
        reasons.append("The recent maximum drawdown is large, showing downside risk.")

    # Price position helps identify whether the price is near the top or bottom of the range.
    if position > 0.85:
        risk_score += 1
        reasons.append("The price is close to the top of its 2023-2025 range, so chasing risk exists.")
    elif position < 0.25:
        trend_score += 1
        reasons.append("The price is in the lower part of its 2023-2025 range.")

    # Higher recent volume can suggest stronger market attention.
    if volume_ratio is not None and volume_ratio > 1.3:
        trend_score += 1
        reasons.append("Recent volume is higher than the 20-day average, showing stronger market attention.")

    # If the user already holds the stock, personal position return affects the warning level.
    if holding and holding["return_rate"] < -0.08:
        risk_score += 3
        reasons.append("Your position loss is larger than 8%, so risk control should be reviewed.")
    elif holding and holding["return_rate"] > 0.12:
        reasons.append("Your position has a positive return, so a trailing stop may help protect profit.")

    # Different trading styles use different risk tolerance levels.
    if style == "conservative":
        if risk_score >= 3:
            signal = "AVOID / RISK WARNING"
        elif trend_score >= 3 and risk_score <= 1:
            signal = "WATCH"
        else:
            signal = "WAIT"
    elif style == "aggressive":
        if risk_score >= 5:
            signal = "AVOID"
        elif trend_score >= 3:
            signal = "STRONG WATCH"
        elif trend_score >= 1:
            signal = "WATCH"
        else:
            signal = "WAIT"
    else:
        if risk_score >= 4:
            signal = "HOLD WITH CAUTION" if holding else "AVOID"
        elif trend_score >= 3 and risk_score <= 2:
            signal = "WATCH"
        elif holding:
            signal = "HOLD"
        else:
            signal = "WAIT"

    # Position-specific override rules are checked last because they are more urgent.
    if holding and holding["return_rate"] < -0.10:
        signal = "STOP LOSS WARNING"
    elif holding and holding["return_rate"] > 0.15 and position > 0.80:
        signal = "TAKE PROFIT WATCH"

    risk_plan = build_risk_plan(indicators, holding)
    return signal, reasons, risk_plan


def build_risk_plan(indicators, holding):
    """
    Build a simple risk plan based on current price, MA20, and holding status.
    The numbers are reference levels for discipline only. They are not price
    predictions and not financial advice.
    """
    current = indicators["current_close"]
    ma20 = indicators["ma20"]

    # Risk reference uses the lower value between a 7% fall from current price
    # and a small break below MA20. This is a simple discipline rule.
    stop_loss = min(current * 0.93, ma20 * 0.98)
    take_profit = current * 1.08
    position_note = "No current position."

    if holding:
        if holding["return_rate"] < 0:
            position_note = "Review whether the loss matches your risk limit."
        else:
            position_note = "Consider using a trailing stop to protect profit."

    return {
        "Stop Loss Ref.": format_money(stop_loss),
        "Profit Zone Ref.": format_money(take_profit),
        "Position Note": position_note,
    }


def choose_data_source(code):
    """
    Choose where the stock data comes from.
    The program first tries BaoStock. If that fails, it offers manual input and
    sample data. This design makes the program more reliable for classroom demos.
    """
    if BAOSTOCK_AVAILABLE:
        try:
            print("Trying to fetch A-share data with BaoStock...")
            prices, volumes = fetch_stock_data(code)
            print("Data fetched successfully.")
            return prices, volumes, "BaoStock"
        except Exception as error:
            print(f"BaoStock data fetch failed: {error}")
    else:
        print("BaoStock is not installed. Online data mode is unavailable.")

    print("\nFallback options:")
    print("1. Enter prices manually")
    print("2. Use sample data")
    choice = read_choice("Your choice: ", ["1", "2"])
    if choice == "1":
        prices, volumes = get_manual_data()
        return prices, volumes, "Manual Input"

    prices, volumes = get_sample_data()
    return prices, volumes, "Sample Demo"


def analyze_stock(code=None, force_sample=False):
    """
    Run one complete stock analysis process.
    This function connects the main steps: get data, choose trading style, ask
    holding information, calculate indicators, generate signal, create a report,
    and print the final result.
    """
    print("\nAnalyze an A-share stock")
    print("-" * 60)

    if force_sample:
        code = "SAMPLE"
        prices, volumes = get_sample_data()
        data_source = "Sample Demo"
    else:
        if code is None:
            code = input("Enter stock code, e.g. 600519 or 000001: ").strip()
        prices, volumes, data_source = choose_data_source(code)

    style = get_trading_style()
    indicators = calculate_indicators(prices, volumes)
    holding = get_holding_info(indicators["current_close"])
    signal, reasons, risk_plan = generate_signal(indicators, style, holding)
    report = StockReport(code, data_source, style, indicators, signal, reasons, risk_plan, holding)
    report_text = report.to_text()

    print()
    print(report_text)


def show_learning_notes():
    """
    Print short educational notes about trading discipline.
    This option supports the project's educational purpose and reminds users
    that the program is not a buy/sell recommendation tool.
    """
    print("\nTrading Discipline Notes")
    print("-" * 60)
    print("1. A positive trend does not remove risk.")
    print("2. High volatility means position size should be smaller.")
    print("3. A stop-loss reference is a discipline tool, not a prediction.")
    print("4. This program avoids direct BUY/SELL advice.")
    print("5. Always combine data analysis with independent judgement.")


def main():
    """
    Display the main menu and control the whole program.
    The while loop allows the user to use different features repeatedly until
    they choose Exit.
    """
    print("=" * 60)
    print("A-Share Radar")
    print("Personal Trading Discipline Assistant")
    print("=" * 60)
    print("For education only. This is not financial advice.")

    while True:
        print("\nMain Menu")
        print("1. Analyze an A-share stock")
        print("2. Use sample demo")
        print("3. Trading discipline notes")
        print("4. Exit")
        choice = read_choice("Choose an option: ", ["1", "2", "3", "4"])

        if choice == "1":
            analyze_stock()
        elif choice == "2":
            analyze_stock(force_sample=True)
        elif choice == "3":
            show_learning_notes()
        else:
            print("Goodbye. Stay disciplined.")
            break


if __name__ == "__main__":
    main()
