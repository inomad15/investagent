#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
US ETF Fund Flow Analysis
Tracks 24 major ETFs, calculates flow scores, and generates AI insights
"""

import os
import json
import pandas as pd
import numpy as np
import yfinance as yf
import requests
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from tqdm import tqdm
from dotenv import load_dotenv

load_dotenv()
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env'))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ETFFlowAnalyzer:
    """Analyze ETF fund flows using volume and price data as proxy"""
    
    def __init__(self, data_dir: str = '.'):
        self.data_dir = data_dir
        self.output_csv = os.path.join(data_dir, 'us_etf_flows.csv')
        self.output_json = os.path.join(data_dir, 'etf_flow_analysis.json')
        
        # 24 Major ETFs to track
        self.etf_list = {
            # Broad Market
            'SPY': {'name': 'S&P 500', 'category': 'Broad Market'},
            'QQQ': {'name': 'NASDAQ 100', 'category': 'Broad Market'},
            'IWM': {'name': 'Russell 2000', 'category': 'Broad Market'},
            'DIA': {'name': 'Dow Jones', 'category': 'Broad Market'},
            # Sector
            'XLK': {'name': 'Technology', 'category': 'Sector'},
            'XLF': {'name': 'Financials', 'category': 'Sector'},
            'XLV': {'name': 'Healthcare', 'category': 'Sector'},
            'XLE': {'name': 'Energy', 'category': 'Sector'},
            'XLY': {'name': 'Consumer Disc.', 'category': 'Sector'},
            'XLP': {'name': 'Consumer Staples', 'category': 'Sector'},
            'XLI': {'name': 'Industrials', 'category': 'Sector'},
            'XLB': {'name': 'Materials', 'category': 'Sector'},
            'XLU': {'name': 'Utilities', 'category': 'Sector'},
            'XLRE': {'name': 'Real Estate', 'category': 'Sector'},
            'XLC': {'name': 'Comm. Services', 'category': 'Sector'},
            # Commodities / Safe Haven
            'GLD': {'name': 'Gold', 'category': 'Commodity'},
            'SLV': {'name': 'Silver', 'category': 'Commodity'},
            'USO': {'name': 'Oil', 'category': 'Commodity'},
            # Fixed Income
            'TLT': {'name': '20+ Year Treasury', 'category': 'Fixed Income'},
            'HYG': {'name': 'High Yield Bond', 'category': 'Fixed Income'},
            'LQD': {'name': 'Investment Grade Bond', 'category': 'Fixed Income'},
            # International
            'EEM': {'name': 'Emerging Markets', 'category': 'International'},
            'EFA': {'name': 'Developed Markets', 'category': 'International'},
            # Volatility
            'VXX': {'name': 'VIX Short-Term', 'category': 'Volatility'},
        }
    
    def calculate_flow_proxy(self, df: pd.DataFrame) -> Dict:
        """
        Calculate fund flow proxy using OBV, Volume Ratio, and Price Momentum
        Returns flow score (0-100) and details
        """
        if len(df) < 20:
            return None
        
        df = df.sort_values('Date').reset_index(drop=True)
        close = df['Close']
        volume = df['Volume']
        
        # 1. OBV Trend
        obv = [0]
        for i in range(1, len(df)):
            if close.iloc[i] > close.iloc[i-1]:
                obv.append(obv[-1] + volume.iloc[i])
            elif close.iloc[i] < close.iloc[i-1]:
                obv.append(obv[-1] - volume.iloc[i])
            else:
                obv.append(obv[-1])
        obv = pd.Series(obv, index=df.index)
        
        obv_change = 0
        if len(obv) >= 20 and obv.iloc[-20] != 0:
            obv_change = (obv.iloc[-1] - obv.iloc[-20]) / abs(obv.iloc[-20]) * 100
        
        # 2. Volume Ratio (5d vs 20d)
        vol_5d = volume.tail(5).mean()
        vol_20d = volume.tail(20).mean()
        vol_ratio = vol_5d / vol_20d if vol_20d > 0 else 1
        
        # 3. Price Momentum
        price_1w = (close.iloc[-1] / close.iloc[-5] - 1) * 100 if len(close) >= 5 else 0
        price_1m = (close.iloc[-1] / close.iloc[-20] - 1) * 100 if len(close) >= 20 else 0
        
        # Calculate Flow Score (0-100)
        score = 50
        
        # OBV contribution (max ±20)
        if obv_change > 15:
            score += 20
        elif obv_change > 5:
            score += 10
        elif obv_change < -15:
            score -= 20
        elif obv_change < -5:
            score -= 10
        
        # Volume ratio contribution (max ±15)
        if vol_ratio > 1.5:
            score += 15
        elif vol_ratio > 1.2:
            score += 8
        elif vol_ratio < 0.7:
            score -= 10
        
        # Price momentum contribution (max ±15)
        if price_1w > 3:
            score += 10
        elif price_1w > 1:
            score += 5
        elif price_1w < -3:
            score -= 10
        elif price_1w < -1:
            score -= 5
        
        if price_1m > 5:
            score += 5
        elif price_1m < -5:
            score -= 5
        
        score = max(0, min(100, score))
        
        # Determine flow direction
        if score >= 70:
            direction = "Strong Inflow"
        elif score >= 55:
            direction = "Inflow"
        elif score >= 45:
            direction = "Neutral"
        elif score >= 30:
            direction = "Outflow"
        else:
            direction = "Strong Outflow"
        
        return {
            'current_price': round(close.iloc[-1], 2),
            'price_change_1w': round(price_1w, 2),
            'price_change_1m': round(price_1m, 2),
            'obv_change_20d': round(obv_change, 2),
            'vol_ratio_5d_20d': round(vol_ratio, 2),
            'flow_score': round(score, 1),
            'flow_direction': direction,
            'avg_volume_20d': int(vol_20d),
        }
    
    def generate_ai_analysis(self, results_df: pd.DataFrame) -> str:
        """Generate AI analysis of ETF flows using Gemini"""
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            return "API Key not configured"
        
        # Build summary for AI
        inflows = results_df[results_df['flow_score'] >= 55].sort_values('flow_score', ascending=False)
        outflows = results_df[results_df['flow_score'] <= 45].sort_values('flow_score')
        
        inflow_text = "\n".join([
            f"- {row['ticker']} ({row['name']}): Score {row['flow_score']}, 1W {row['price_change_1w']:+.1f}%"
            for _, row in inflows.head(10).iterrows()
        ])
        
        outflow_text = "\n".join([
            f"- {row['ticker']} ({row['name']}): Score {row['flow_score']}, 1W {row['price_change_1w']:+.1f}%"
            for _, row in outflows.head(10).iterrows()
        ])
        
        prompt = f"""ETF 자금 흐름을 분석하고 투자 인사이트를 제공하세요.

자금 유입 ETF:
{inflow_text}

자금 유출 ETF:
{outflow_text}

요청:
1. 현재 자금 흐름 요약 (어느 자산으로 이동 중인지)
2. 이것이 의미하는 시장 심리
3. 섹터 로테이션 관점
4. 투자 전략 제안
한국어로 간결하게 작성."""
        
        try:
            url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3-pro-preview:generateContent"
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1500}
            }
            resp = requests.post(f"{url}?key={api_key}", json=payload, timeout=30)
            if resp.status_code == 200:
                return resp.json()['candidates'][0]['content']['parts'][0]['text']
        except Exception as e:
            logger.error(f"AI analysis error: {e}")
        
        return "AI analysis unavailable"
    
    def run(self) -> pd.DataFrame:
        """Run ETF flow analysis"""
        logger.info("🚀 Starting ETF Flow Analysis...")
        
        results = []
        tickers = list(self.etf_list.keys())
        
        # Download all ETF data at once
        logger.info(f"📊 Downloading data for {len(tickers)} ETFs...")
        try:
            data = yf.download(tickers, period='3mo', progress=False)
        except Exception as e:
            logger.error(f"Failed to download ETF data: {e}")
            return pd.DataFrame()
        
        for ticker in tqdm(tickers, desc="Analyzing ETF flows"):
            try:
                etf_info = self.etf_list[ticker]
                
                # Extract single ticker data from multi-ticker download
                if isinstance(data.columns, pd.MultiIndex):
                    ticker_data = pd.DataFrame({
                        'Date': data.index,
                        'Close': data['Close'][ticker].values,
                        'Volume': data['Volume'][ticker].values,
                        'High': data['High'][ticker].values,
                        'Low': data['Low'][ticker].values,
                    }).dropna()
                else:
                    # Single ticker case
                    ticker_data = data.reset_index().rename(columns={
                        'index': 'Date'
                    })
                
                if len(ticker_data) < 20:
                    continue
                
                flow = self.calculate_flow_proxy(ticker_data)
                
                if flow:
                    result = {
                        'ticker': ticker,
                        'name': etf_info['name'],
                        'category': etf_info['category'],
                        **flow
                    }
                    results.append(result)
                    
            except Exception as e:
                logger.debug(f"Error analyzing {ticker}: {e}")
                continue
        
        if not results:
            logger.warning("No ETF results generated")
            return pd.DataFrame()
        
        results_df = pd.DataFrame(results)
        
        # Save CSV
        results_df.to_csv(self.output_csv, index=False)
        logger.info(f"✅ Saved ETF flows to {self.output_csv}")
        
        # Generate AI analysis
        logger.info("🤖 Generating AI analysis...")
        ai_analysis = self.generate_ai_analysis(results_df)
        
        # Save JSON with AI analysis
        output = {
            'timestamp': datetime.now().isoformat(),
            'etf_flows': results_df.to_dict('records'),
            'ai_analysis': ai_analysis,
            'summary': {
                'total_etfs': len(results_df),
                'strong_inflow': len(results_df[results_df['flow_direction'] == 'Strong Inflow']),
                'inflow': len(results_df[results_df['flow_direction'] == 'Inflow']),
                'neutral': len(results_df[results_df['flow_direction'] == 'Neutral']),
                'outflow': len(results_df[results_df['flow_direction'] == 'Outflow']),
                'strong_outflow': len(results_df[results_df['flow_direction'] == 'Strong Outflow']),
            }
        }
        
        with open(self.output_json, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        logger.info(f"✅ Saved AI analysis to {self.output_json}")
        
        # Print summary
        logger.info("\n📊 ETF Flow Summary:")
        for direction in ['Strong Inflow', 'Inflow', 'Neutral', 'Outflow', 'Strong Outflow']:
            count = len(results_df[results_df['flow_direction'] == direction])
            logger.info(f"   {direction}: {count} ETFs")
        
        return results_df


def main():
    """Main execution"""
    import argparse
    
    parser = argparse.ArgumentParser(description='ETF Flow Analysis')
    parser.add_argument('--dir', default='.', help='Data directory')
    args = parser.parse_args()
    
    analyzer = ETFFlowAnalyzer(data_dir=args.dir)
    results = analyzer.run()
    
    if not results.empty:
        print("\n📈 Top Inflows:")
        top = results.nlargest(5, 'flow_score')
        for _, row in top.iterrows():
            print(f"   {row['ticker']} ({row['name']}): Score {row['flow_score']} | {row['flow_direction']}")
        
        print("\n📉 Top Outflows:")
        bottom = results.nsmallest(5, 'flow_score')
        for _, row in bottom.iterrows():
            print(f"   {row['ticker']} ({row['name']}): Score {row['flow_score']} | {row['flow_direction']}")


if __name__ == "__main__":
    main()
