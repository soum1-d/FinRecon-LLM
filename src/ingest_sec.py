"""
SEC EDGAR Downloader & Financial Statement Parser
Downloads 10-K filings for AAPL, MSFT, GOOGL using sec-edgar-downloader
and extracts financial tables (Income Statement, Balance Sheet, Cash Flow).
"""

import os
import glob
import json
from pathlib import Path
from bs4 import BeautifulSoup
from sec_edgar_downloader import Downloader

DATA_DIR = Path(__file__).parent.parent / "data"
RAW_SEC_DIR = DATA_DIR / "raw_sec"
TICKERS = ["AAPL", "MSFT", "GOOGL"]
USER_AGENT_EMAIL = "financial.analyst@example.com"
COMPANY_NAME = "EnterpriseFinancialAnalyst"

def download_filings():
    """Downloads 10-K filings for target companies."""
    print(f"Downloading 10-K filings for: {', '.join(TICKERS)}...")
    dl = Downloader(COMPANY_NAME, USER_AGENT_EMAIL, RAW_SEC_DIR)
    for ticker in TICKERS:
        try:
            print(f"--> Fetching 10-K for {ticker}...")
            dl.get("10-K", ticker, limit=1, download_details=False)
        except Exception as e:
            print(f"Error downloading {ticker}: {e}")

def parse_html_tables(file_path):
    """Extracts tables from SEC HTML filing."""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        soup = BeautifulSoup(f.read(), "lxml")
    
    tables = []
    for idx, table in enumerate(soup.find_all("table")):
        rows = []
        for tr in table.find_all("tr"):
            cells = [td.get_text(strip=True) for td in tr.find_all(["td", "th"])]
            if any(cells):
                rows.append(" | ".join(cells))
        if len(rows) > 3:  # Only save meaningful tables
            tables.append("\n".join(rows))
    return tables

def process_downloaded_filings():
    """Processes downloaded html filings into markdown table data."""
    output_data = []
    for ticker in TICKERS:
        ticker_dir = RAW_SEC_DIR / "sec-edgar-filings" / ticker / "10-K"
        if not ticker_dir.exists():
            continue
        
        for html_file in ticker_dir.rglob("*.txt"):
            print(f"Parsing filing: {html_file.name}")
            tables = parse_html_tables(html_file)
            output_data.append({
                "ticker": ticker,
                "file": html_file.name,
                "table_count": len(tables),
                "sample_tables": tables[:5]
            })
            
    parsed_file = DATA_DIR / "parsed_sec_tables.json"
    with open(parsed_file, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2)
    print(f"Saved parsed tables to {parsed_file}")

if __name__ == "__main__":
    RAW_SEC_DIR.mkdir(parents=True, exist_ok=True)
    download_filings()
    process_downloaded_filings()
