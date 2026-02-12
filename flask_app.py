
import os
import json
import math
import pandas as pd
import yfinance as yf
from flask import Flask, render_template, jsonify, request
import traceback
from datetime import datetime

app = Flask(__name__)

# Sector mapping for major US stocks (S&P 500 + popular stocks)
SECTOR_MAP = {
    # Technology
    'AAPL': 'Tech', 'MSFT': 'Tech', 'NVDA': 'Tech', 'AVGO': 'Tech', 'ORCL': 'Tech',
    'CRM': 'Tech', 'AMD': 'Tech', 'ADBE': 'Tech', 'CSCO': 'Tech', 'INTC': 'Tech',
    'IBM': 'Tech', 'MU': 'Tech', 'QCOM': 'Tech', 'TXN': 'Tech', 'NOW': 'Tech',
    'AMAT': 'Tech', 'LRCX': 'Tech', 'KLAC': 'Tech', 'SNPS': 'Tech', 'CDNS': 'Tech',
    'ADI': 'Tech', 'MRVL': 'Tech', 'FTNT': 'Tech', 'PANW': 'Tech', 'CRWD': 'Tech',
    'SNOW': 'Tech', 'DDOG': 'Tech', 'ZS': 'Tech', 'NET': 'Tech', 'PLTR': 'Tech',
    'DELL': 'Tech', 'HPQ': 'Tech', 'HPE': 'Tech', 'KEYS': 'Tech', 'SWKS': 'Tech',
    # Financials
    'BRK-B': 'Fin', 'JPM': 'Fin', 'V': 'Fin', 'MA': 'Fin', 'BAC': 'Fin',
    'WFC': 'Fin', 'GS': 'Fin', 'MS': 'Fin', 'SPGI': 'Fin', 'AXP': 'Fin',
    'C': 'Fin', 'BLK': 'Fin', 'SCHW': 'Fin', 'CME': 'Fin', 'CB': 'Fin',
    'PGR': 'Fin', 'MMC': 'Fin', 'AON': 'Fin', 'ICE': 'Fin', 'MCO': 'Fin',
    'USB': 'Fin', 'PNC': 'Fin', 'TFC': 'Fin', 'AIG': 'Fin', 'MET': 'Fin',
    'PRU': 'Fin', 'ALL': 'Fin', 'TRV': 'Fin', 'COIN': 'Fin', 'HOOD': 'Fin',
    # Healthcare
    'LLY': 'Health', 'UNH': 'Health', 'JNJ': 'Health', 'ABBV': 'Health', 'MRK': 'Health',
    'PFE': 'Health', 'TMO': 'Health', 'ABT': 'Health', 'DHR': 'Health', 'BMY': 'Health',
    'AMGN': 'Health', 'GILD': 'Health', 'VRTX': 'Health', 'ISRG': 'Health', 'MDT': 'Health',
    'SYK': 'Health', 'BSX': 'Health', 'REGN': 'Health', 'ZTS': 'Health', 'ELV': 'Health',
    'CI': 'Health', 'HUM': 'Health', 'CVS': 'Health', 'MCK': 'Health', 'CAH': 'Health',
    'GEHC': 'Health', 'DXCM': 'Health', 'IQV': 'Health', 'BIIB': 'Health', 'MRNA': 'Health',
    # Energy
    'XOM': 'Energy', 'CVX': 'Energy', 'COP': 'Energy', 'SLB': 'Energy', 'EOG': 'Energy',
    'MPC': 'Energy', 'PSX': 'Energy', 'VLO': 'Energy', 'OXY': 'Energy', 'WMB': 'Energy',
    'DVN': 'Energy', 'HES': 'Energy', 'HAL': 'Energy', 'BKR': 'Energy', 'KMI': 'Energy',
    'FANG': 'Energy', 'PXD': 'Energy', 'TRGP': 'Energy', 'OKE': 'Energy', 'ET': 'Energy',
    # Consumer Discretionary
    'AMZN': 'Cons', 'TSLA': 'Cons', 'HD': 'Cons', 'MCD': 'Cons', 'NKE': 'Cons',
    'LOW': 'Cons', 'SBUX': 'Cons', 'TJX': 'Cons', 'BKNG': 'Cons', 'CMG': 'Cons',
    'ORLY': 'Cons', 'AZO': 'Cons', 'ROST': 'Cons', 'DHI': 'Cons', 'LEN': 'Cons',
    'GM': 'Cons', 'F': 'Cons', 'MAR': 'Cons', 'HLT': 'Cons', 'YUM': 'Cons',
    'DG': 'Cons', 'DLTR': 'Cons', 'BBY': 'Cons', 'ULTA': 'Cons', 'POOL': 'Cons',
    'LULU': 'Cons',  # lululemon athletica
    # Consumer Staples
    'WMT': 'Staple', 'PG': 'Staple', 'COST': 'Staple', 'KO': 'Staple', 'PEP': 'Staple',
    'PM': 'Staple', 'MDLZ': 'Staple', 'MO': 'Staple', 'CL': 'Staple', 'KMB': 'Staple',
    'GIS': 'Staple', 'K': 'Staple', 'HSY': 'Staple', 'SYY': 'Staple', 'STZ': 'Staple',
    'KHC': 'Staple', 'KR': 'Staple', 'EL': 'Staple', 'CHD': 'Staple', 'CLX': 'Staple',
    'KDP': 'Staple', 'TAP': 'Staple', 'ADM': 'Staple', 'BG': 'Staple', 'MNST': 'Staple',
    # Industrials
    'CAT': 'Indust', 'GE': 'Indust', 'RTX': 'Indust', 'HON': 'Indust', 'UNP': 'Indust',
    'BA': 'Indust', 'DE': 'Indust', 'LMT': 'Indust', 'UPS': 'Indust', 'MMM': 'Indust',
    'GD': 'Indust', 'NOC': 'Indust', 'CSX': 'Indust', 'NSC': 'Indust', 'WM': 'Indust',
    'EMR': 'Indust', 'ETN': 'Indust', 'ITW': 'Indust', 'PH': 'Indust', 'ROK': 'Indust',
    'FDX': 'Indust', 'CARR': 'Indust', 'TT': 'Indust', 'PCAR': 'Indust', 'FAST': 'Indust',
    # Materials
    'LIN': 'Mater', 'APD': 'Mater', 'SHW': 'Mater', 'FCX': 'Mater', 'ECL': 'Mater',
    'NEM': 'Mater', 'NUE': 'Mater', 'DOW': 'Mater', 'DD': 'Mater', 'VMC': 'Mater',
    'CTVA': 'Mater', 'PPG': 'Mater', 'MLM': 'Mater', 'IP': 'Mater', 'PKG': 'Mater',
    'ALB': 'Mater', 'GOLD': 'Mater', 'FMC': 'Mater', 'CF': 'Mater', 'MOS': 'Mater',
    # Utilities
    'NEE': 'Util', 'SO': 'Util', 'DUK': 'Util', 'CEG': 'Util', 'SRE': 'Util',
    'AEP': 'Util', 'D': 'Util', 'PCG': 'Util', 'EXC': 'Util', 'XEL': 'Util',
    'ED': 'Util', 'WEC': 'Util', 'ES': 'Util', 'AWK': 'Util', 'DTE': 'Util',
    # Real Estate
    'PLD': 'REIT', 'AMT': 'REIT', 'EQIX': 'REIT', 'SPG': 'REIT', 'PSA': 'REIT',
    'O': 'REIT', 'WELL': 'REIT', 'DLR': 'REIT', 'CCI': 'REIT', 'AVB': 'REIT',
    'CBRE': 'REIT', 'SBAC': 'REIT', 'WY': 'REIT', 'EQR': 'REIT', 'VTR': 'REIT',
    # Communication Services
    'META': 'Comm', 'GOOGL': 'Comm', 'GOOG': 'Comm', 'NFLX': 'Comm', 'DIS': 'Comm',
    'T': 'Comm', 'VZ': 'Comm', 'CMCSA': 'Comm', 'TMUS': 'Comm', 'CHTR': 'Comm',
    'EA': 'Comm', 'TTWO': 'Comm', 'RBLX': 'Comm', 'PARA': 'Comm', 'WBD': 'Comm',
    'MTCH': 'Comm', 'LYV': 'Comm', 'OMC': 'Comm', 'IPG': 'Comm', 'FOXA': 'Comm',
    # IT Services & Software
    'EPAM': 'Tech', 'ALGN': 'Health',
}

# Persistent sector cache file
SECTOR_CACHE_FILE = os.path.join('.', 'sector_cache.json')

def _load_sector_cache() -> dict:
    """Load sector cache from file"""
    try:
        if os.path.exists(SECTOR_CACHE_FILE):
            with open(SECTOR_CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except:
        pass
    return {}

def _save_sector_cache(cache: dict):
    """Save sector cache to file"""
    try:
        # Ensure directory exists
        # os.makedirs(os.path.dirname(SECTOR_CACHE_FILE), exist_ok=True)
        with open(SECTOR_CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving sector cache: {e}")

# Load cache at startup
_sector_cache = _load_sector_cache()

def get_sector(ticker: str) -> str:
    """Get sector for a ticker, auto-fetch from yfinance if not in SECTOR_MAP"""
    global _sector_cache
    
    # Check static map first
    if ticker in SECTOR_MAP:
        return SECTOR_MAP[ticker]
    
    # Check persistent cache
    if ticker in _sector_cache:
        return _sector_cache[ticker]
    
    # Fetch from yfinance and save to file
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        sector = info.get('sector', '')
        
        # Map sector to short code
        sector_short_map = {
            'Technology': 'Tech', 'Information Technology': 'Tech',
            'Healthcare': 'Health', 'Health Care': 'Health',
            'Financials': 'Fin', 'Financial Services': 'Fin',
            'Consumer Discretionary': 'Cons', 'Consumer Cyclical': 'Cons',
            'Consumer Staples': 'Staple', 'Consumer Defensive': 'Staple',
            'Energy': 'Energy',
            'Industrials': 'Indust',
            'Materials': 'Mater', 'Basic Materials': 'Mater',
            'Utilities': 'Util',
            'Real Estate': 'REIT',
            'Communication Services': 'Comm',
        }
        
        short_sector = sector_short_map.get(sector, sector[:5] if sector else '-')
        
        # Save to cache and persist to file
        _sector_cache[ticker] = short_sector
        _save_sector_cache(_sector_cache)
        print(f"✅ Cached sector for {ticker}: {short_sector}")
        
        return short_sector
    except Exception as e:
        print(f"Error fetching sector for {ticker}: {e}")
        _sector_cache[ticker] = '-'
        _save_sector_cache(_sector_cache)
        return '-'

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/us/portfolio')
def get_us_portfolio_data():
    """US Market Portfolio Data - Market Indices"""
    try:
        market_indices = []
        
        # US Market Indices
        indices_map = {
            '^DJI': 'Dow Jones',
            '^GSPC': 'S&P 500',
            '^IXIC': 'NASDAQ',
            '^RUT': 'Russell 2000',
            '^VIX': 'VIX',
            'GC=F': 'Gold',
            'CL=F': 'Crude Oil',
            'BTC-USD': 'Bitcoin',
            '^TNX': '10Y Treasury',
            'DX-Y.NYB': 'Dollar Index',
            'KRW=X': 'USD/KRW'
        }
        
        # Fetch each ticker individually with error handling
        for ticker, name in indices_map.items():
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(period='5d')
                
                if not hist.empty and len(hist) >= 2:
                    current_val = float(hist['Close'].iloc[-1])
                    prev_val = float(hist['Close'].iloc[-2])
                    change = current_val - prev_val
                    change_pct = (change / prev_val) * 100
                    
                    market_indices.append({
                        'name': name,
                        'price': f"{current_val:,.2f}",
                        'change': f"{change:+,.2f}",
                        'change_pct': round(change_pct, 2),
                        'color': 'green' if change >= 0 else 'red'
                    })
                elif not hist.empty:
                    current_val = float(hist['Close'].iloc[-1])
                    market_indices.append({
                        'name': name,
                        'price': f"{current_val:,.2f}",
                        'change': "0.00",
                        'change_pct': 0,
                        'color': 'gray'
                    })
            except Exception as e:
                print(f"Error fetching {ticker} ({name}): {e}")

        return jsonify({
            'market_indices': market_indices,
            'top_holdings': [],
            'style_box': {}
        })
        
    except Exception as e:
        print(f"Error getting US portfolio data: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/us/smart-money')
def get_us_smart_money():
    """Get Smart Money Picks with performance tracking"""
    try:
        # Try to load tracked picks with performance
        current_file = os.path.join('.', 'smart_money_current.json')
        
        if os.path.exists(current_file):
            with open(current_file, 'r', encoding='utf-8') as f:
                snapshot = json.load(f)
            
            # Batch fetch current prices for performance calculation
            tickers = [p['ticker'] for p in snapshot['picks']]
            current_prices = {}
            
            if tickers:
                try:
                    # Batch download
                    df = yf.download(tickers, period='5d', interval='1d', progress=False)['Close']
                    
                    if not df.empty:
                        # Handle single ticker (Series) vs multiple (DataFrame)
                        if isinstance(df, pd.Series):
                             if not df.empty:
                                current_prices[tickers[0]] = float(df.iloc[-1])
                        else:
                            last_row = df.iloc[-1]
                            for ticker in tickers:
                                if ticker in last_row:
                                    val = last_row[ticker]
                                    if not pd.isna(val):
                                        current_prices[ticker] = float(val)
                except Exception as e:
                    print(f"Error batch fetching prices: {e}")

            # Handle NaN values
            def safe_float(v):
                return 0.0 if (isinstance(v, float) and math.isnan(v)) else float(v)

            # Add performance data to picks
            picks_with_perf = []
            for pick in snapshot['picks']:
                ticker = pick['ticker']
                price_at_rec = pick.get('current_price', 0) or 0
                current_price = current_prices.get(ticker, price_at_rec) or price_at_rec or 0

                price_at_rec = safe_float(price_at_rec)
                current_price = safe_float(current_price)
                
                if price_at_rec > 0:
                    change_pct = ((current_price / price_at_rec) - 1) * 100
                else:
                    change_pct = 0.0
                
                picks_with_perf.append({
                    **pick,
                    'sector': get_sector(ticker),
                    'current_price': round(current_price, 2),
                    'price_at_rec': round(price_at_rec, 2),
                    'change_since_rec': round(change_pct, 2)
                })
            
            return jsonify({
                'analysis_date': snapshot.get('analysis_date', ''),
                'analysis_timestamp': snapshot.get('analysis_timestamp', ''),
                'top_picks': picks_with_perf,
                'summary': {
                    'total_analyzed': len(picks_with_perf),
                    'avg_score': round(sum(p.get('composite_score', 0) for p in picks_with_perf) / len(picks_with_perf), 1) if picks_with_perf else 0
                }
            })
        else:
             return jsonify({'error': 'No smart money data found'}), 404
             
    except Exception as e:
        print(f"Error getting smart money picks: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/us/stock-chart/<ticker>')
def get_us_stock_chart(ticker):
    """Get OHLC data for charts via yfinance"""
    try:
        period = request.args.get('period', '1y')
        # Map period to yfinance format
        period_map = {
            '1D': '1d', '1W': '5d', '1M': '1mo', '3M': '3mo',
            '6M': '6mo', '1Y': '1y', '5Y': '5y', 'All': 'max'
        }
        yf_period = period_map.get(period, '1y')
        interval = '1d'
        if yf_period in ['1d', '5d']:
            interval = '15m' if yf_period == '5d' else '5m'
            
        stock = yf.Ticker(ticker)
        hist = stock.history(period=yf_period, interval=interval)
        
        data = []
        for date, row in hist.iterrows():
            data.append({
                'time': date.strftime('%Y-%m-%d'),
                'open': row['Open'],
                'high': row['High'],
                'low': row['Low'],
                'close': row['Close'],
                'volume': row['Volume']
            })
            
        return jsonify({'data': data})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/us/etf-flows')
def get_us_etf_flows():
    """Get ETF flows and AI analysis"""
    try:
        # Load CSV
        csv_file = os.path.join('.', 'us_etf_flows.csv')
        flows = []
        if os.path.exists(csv_file):
            df = pd.read_csv(csv_file)
            flows = df.to_dict(orient='records')
            
        # Load AI Analysis
        json_file = os.path.join('.', 'etf_flow_analysis.json')
        ai_analysis = ""
        if os.path.exists(json_file):
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                ai_analysis = data.get('ai_analysis', '')
                
        # Sort by flow score/volume
        inflows = sorted([f for f in flows if f.get('flow_direction') == 'Inflow'], key=lambda x: x.get('flow_score',0), reverse=True)[:5]
        outflows = sorted([f for f in flows if f.get('flow_direction') == 'Outflow'], key=lambda x: x.get('flow_score',0), reverse=True)[:5]
        
        return jsonify({
            'inflows': inflows,
            'outflows': outflows,
            'ai_analysis': ai_analysis
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/us/macro-analysis')
def get_us_macro_analysis():
    """Get Macro Analysis"""
    try:
        lang = request.args.get('lang', 'ko')
        filename = 'macro_analysis.json' if lang == 'ko' else 'macro_analysis_en.json'
        filepath = os.path.join('.', filename)
        
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                return jsonify(json.load(f))
        return jsonify({'error': 'No macro analysis found'}), 404
    except Exception as e:
         return jsonify({'error': str(e)}), 500

@app.route('/api/us/technical-indicators/<ticker>')
def get_technical_indicators(ticker):
    """Calculate indicators (BB, RSI, MACD, S/R) on the fly"""
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period='1y')
        
        if hist.empty:
            return jsonify({})

        # Calculate Bollinger Bands
        hist['MA20'] = hist['Close'].rolling(window=20).mean()
        hist['STD20'] = hist['Close'].rolling(window=20).std()
        hist['Upper'] = hist['MA20'] + (hist['STD20'] * 2)
        hist['Lower'] = hist['MA20'] - (hist['STD20'] * 2)
        
        # Calculate RSI
        delta = hist['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        hist['RSI'] = 100 - (100 / (1 + rs))
        
        # Calculate MACD
        exp12 = hist['Close'].ewm(span=12, adjust=False).mean()
        exp26 = hist['Close'].ewm(span=26, adjust=False).mean()
        macd = exp12 - exp26
        signal = macd.ewm(span=9, adjust=False).mean()
        histogram = macd - signal
        
        hist['MACD'] = macd
        hist['Signal'] = signal
        hist['Histogram'] = histogram
        
        # Calculate Support/Resistance (Simple 3-month High/Low)
        recent_high = hist['High'].tail(60).max()
        recent_low = hist['Low'].tail(60).min()
        
        # Prepare data structures
        bb_upper = []
        bb_lower = []
        bb_middle = []
        rsi_data = []
        macd_line = []
        macd_signal = []
        macd_hist = []

        # Helper for safe float
        def val(v): return float(v) if not pd.isna(v) else None

        for date, row in hist.iterrows():
            d_str = date.strftime('%Y-%m-%d')
            
            if val(row['Upper']):
                bb_upper.append({'time': d_str, 'value': val(row['Upper'])})
                bb_lower.append({'time': d_str, 'value': val(row['Lower'])})
                bb_middle.append({'time': d_str, 'value': val(row['MA20'])})
            
            if val(row['RSI']):
                rsi_data.append({'time': d_str, 'value': val(row['RSI'])})

            if val(row['MACD']):
                macd_line.append({'time': d_str, 'value': val(row['MACD'])})
                macd_signal.append({'time': d_str, 'value': val(row['Signal'])})
                macd_hist.append({'time': d_str, 'value': val(row['Histogram'])})
                
        return jsonify({
            'bollinger': {
                'upper': bb_upper,
                'lower': bb_lower,
                'middle': bb_middle
            },
            'rsi': rsi_data,
            'macd': {
                'macd_line': macd_line,
                'signal_line': macd_signal,
                'histogram': macd_hist
            },
            'support_resistance': {
                'support': [float(recent_low) if not pd.isna(recent_low) else 0.0], 
                'resistance': [float(recent_high) if not pd.isna(recent_high) else 0.0]
            }
        })
    except Exception as e:
        print(f"Indicator Error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/us/options-flow')
def get_options_flow():
    """Get Option Flow Data"""
    try:
        filepath = os.path.join('.', 'options_flow.json')
        if os.path.exists(filepath):
            with open(filepath, 'r') as f:
                return jsonify(json.load(f))
        return jsonify({'options_flow': []})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/realtime-prices', methods=['POST'])
def get_realtime_prices():
    try:
        req_data = request.json
        tickers = req_data.get('tickers', [])
        if not tickers:
            return jsonify({})
        
        # Use yfinance batch download for speed
        if len(tickers) > 0:
            price_data = yf.download(tickers, period='1d', interval='1m', progress=False, group_by='ticker')
            prices = {}
            for ticker in tickers:
                try:
                    # Handle multi-index columns if multiple tickers
                    if len(tickers) > 1:
                        df = price_data[ticker]
                    else:
                        df = price_data
                    
                    if not df.empty:
                        last_row = df.iloc[-1]
                        # Safe float conversion
                        def safe_float(v):
                             return float(v) if not pd.isna(v) else 0.0

                        prices[ticker] = {
                            'current': safe_float(last_row['Close']), 
                            'open': safe_float(last_row['Open']),
                            'high': safe_float(last_row['High']),
                            'low': safe_float(last_row['Low']),
                            'volume': int(last_row['Volume']) if not pd.isna(last_row['Volume']) else 0,
                            'date': str(last_row.name)
                        }
                except Exception as e:
                    print(f"Error parsing realtime data for {ticker}: {e}")
            return jsonify(prices)
        return jsonify({})
    except Exception as e:
        print(f"Realtime Error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/us/calendar')
def get_us_calendar():
    try:
        # Check for cached calendar file
        cal_file = 'us_calendar.json'
        if os.path.exists(cal_file):
            with open(cal_file, 'r', encoding='utf-8') as f:
                return jsonify(json.load(f))
        
        # Return empty structure if no file
        return jsonify({
            'week_start': datetime.now().strftime('%Y-%m-%d'),
            'week_end': datetime.now().strftime('%Y-%m-%d'),
            'events': []
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/us/ai-summary/<ticker>')
def get_ai_summary(ticker):
    try:
        # Check for individual stock summary file
        # Format: ai_summary_TICKER.json
        summary_file = f"ai_summary_{ticker}.json"
        if os.path.exists(summary_file):
             with open(summary_file, 'r', encoding='utf-8') as f:
                return jsonify(json.load(f))
        
        # Placeholder
        return jsonify({
            'summary': f"**{ticker}**에 대한 AI 분석 리포트가 아직 생성되지 않았습니다. 실시간 분석 요청을 처리 중입니다...",
            'updated': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/us/history-dates')
def get_history_dates():
    try:
        import glob
        files = glob.glob('smart_money_*.json')
        dates = []
        for f in files:
            if 'current' in f: continue
            try:
                # Expecting smart_money_YYYY-MM-DD.json
                # Remove prefix and extension
                date_str = f.replace('smart_money_', '').replace('.json', '')
                # Simple validation
                if len(date_str) == 10 and date_str[4] == '-':
                    dates.append(date_str)
            except: pass
        dates.sort(reverse=True)
        return jsonify({'dates': dates})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/us/history/<date>')
def get_history_data(date):
    try:
        filename = f'smart_money_{date}.json'
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                return jsonify(json.load(f))
        return jsonify({'error': 'History not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stock/<ticker>')
def get_stock_summary(ticker):
    """General stock endpoint for summary chart"""
    return get_us_stock_chart(ticker)

@app.route('/api/us/sector-heatmap')
def get_sector_heatmap():
    """Get Heatmap Data"""
    try:
        filepath = os.path.join('.', 'sector_heatmap.json')
        if os.path.exists(filepath):
             with open(filepath, 'r', encoding='utf-8') as f:
                return jsonify(json.load(f))
        return jsonify({'error': 'No heatmap data'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=8080)
