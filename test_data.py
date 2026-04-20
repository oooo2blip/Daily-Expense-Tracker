import pandas as pd
import os
from datetime import datetime
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data import load_data, get_available_years

print("Testing load_data() function...")
df = load_data()
print(f"DataFrame shape: {df.shape}")
print(f"DataFrame columns: {df.columns.tolist()}")

if not df.empty:
    print(f"\nDate column type: {df['日期'].dtype}")
    print(f"Date column first 5 values: {df['日期'].head().tolist()}")
    
    print("\nTesting get_available_years() function...")
    try:
        years = get_available_years(df)
        print(f"Available years: {years}")
        print("All tests passed!")
    except Exception as e:
        print(f"get_available_years() error: {e}")
        import traceback
        traceback.print_exc()
else:
    print("\nDataFrame is empty, creating test data...")
    
    test_df = pd.DataFrame({
        '日期': ['2026-04-18', '2026-04-19', '2026-04-20'],
        '类别': ['餐饮', '交通', '购物'],
        '金额': [50.0, 20.0, 100.0],
        '备注': ['午餐', '地铁', '日用品'],
        '支付方式': ['微信', '支付宝', '信用卡']
    })
    
    print(f"Test DataFrame shape: {test_df.shape}")
    print(f"Test DataFrame date column type: {test_df['日期'].dtype}")
    
    print("\nManual date column conversion...")
    test_df['日期'] = pd.to_datetime(test_df['日期'], errors='coerce')
    print(f"Converted date column type: {test_df['日期'].dtype}")
    
    print("\nTesting date accessor...")
    try:
        years = test_df['日期'].dt.year.unique()
        print(f"Years: {years}")
        months = test_df['日期'].dt.month.unique()
        print(f"Months: {months}")
        print("Date accessor test passed!")
    except Exception as e:
        print(f"Date accessor error: {e}")
        import traceback
        traceback.print_exc()

print("\nTest completed!")
