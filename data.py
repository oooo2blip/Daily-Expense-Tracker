import pandas as pd
import os
from datetime import datetime
from config import CATEGORIES, PAYMENT_METHODS

DATA_FILE = 'data/expenses.csv'
BUDGET_FILE = 'data/budget.json'

def init_data_dir():
    if not os.path.exists('data'):
        os.makedirs('data')

def load_budget():
    """加载预算设置"""
    import json
    if os.path.exists(BUDGET_FILE):
        try:
            with open(BUDGET_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_budget(budget_dict):
    """保存预算设置"""
    import json
    init_data_dir()
    with open(BUDGET_FILE, 'w', encoding='utf-8') as f:
        json.dump(budget_dict, f, ensure_ascii=False, indent=2)

def load_data():
    init_data_dir()
    if os.path.exists(DATA_FILE):
        try:
            df = pd.read_csv(DATA_FILE, parse_dates=['日期'])
            df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
            df['金额'] = pd.to_numeric(df['金额'], errors='coerce')
            return df
        except Exception as e:
            return pd.DataFrame(columns=['日期', '类别', '金额', '备注', '支付方式'])
    return pd.DataFrame(columns=['日期', '类别', '金额', '备注', '支付方式'])

def save_data(df):
    init_data_dir()
    df.to_csv(DATA_FILE, index=False, encoding='utf-8-sig')

def add_expense(date, category, amount, note, payment_method):
    df = load_data()
    new_expense = pd.DataFrame({
        '日期': [date],
        '类别': [category],
        '金额': [float(amount)],
        '备注': [note if note else ''],
        '支付方式': [payment_method]
    })
    df = pd.concat([df, new_expense], ignore_index=True)
    save_data(df)
    return df

def update_expense(index, date, category, amount, note, payment_method):
    df = load_data()
    if 0 <= index < len(df):
        df.loc[index, '日期'] = date
        df.loc[index, '类别'] = category
        df.loc[index, '金额'] = float(amount)
        df.loc[index, '备注'] = note if note else ''
        df.loc[index, '支付方式'] = payment_method
        save_data(df)
    return df

def delete_expense(index):
    df = load_data()
    if 0 <= index < len(df):
        df = df.drop(index).reset_index(drop=True)
        save_data(df)
    return df

def get_monthly_summary(df, year, month):
    if df.empty:
        return {
            'total': 0,
            'category_summary': pd.DataFrame(),
            'payment_summary': pd.DataFrame(),
            'daily_summary': pd.DataFrame(),
            'count': 0
        }
    
    df = df.copy()
    df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
    df = df.dropna(subset=['日期'])
    
    if df.empty:
        return {
            'total': 0,
            'category_summary': pd.DataFrame(),
            'payment_summary': pd.DataFrame(),
            'daily_summary': pd.DataFrame(),
            'count': 0
        }
    
    filtered = df[(df['日期'].dt.year == year) & (df['日期'].dt.month == month)]
    
    total = filtered['金额'].sum()
    
    category_summary = filtered.groupby('类别')['金额'].sum().sort_values(ascending=False).reset_index()
    category_summary.columns = ['类别', '金额']
    category_summary['占比'] = category_summary['金额'] / total if total > 0 else 0
    
    payment_summary = filtered.groupby('支付方式')['金额'].sum().sort_values(ascending=False).reset_index()
    payment_summary.columns = ['支付方式', '金额']
    
    daily_summary = filtered.groupby(filtered['日期'].dt.date)['金额'].sum().reset_index()
    daily_summary.columns = ['日期', '金额']
    
    return {
        'total': total,
        'category_summary': category_summary,
        'payment_summary': payment_summary,
        'daily_summary': daily_summary,
        'count': len(filtered)
    }

def get_trend_data(df, months=6):
    if df.empty:
        return pd.DataFrame()
    
    df = df.copy()
    df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
    df = df.dropna(subset=['日期'])
    
    if df.empty:
        return pd.DataFrame()
    
    df['年月'] = df['日期'].dt.to_period('M')
    
    trend = df.groupby('年月')['金额'].sum().reset_index()
    trend['年月'] = trend['年月'].astype(str)
    trend = trend.sort_values('年月', ascending=True).tail(months)
    
    return trend

def get_category_trend(df):
    if df.empty:
        return pd.DataFrame()
    
    df = df.copy()
    df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
    df = df.dropna(subset=['日期'])
    
    if df.empty:
        return pd.DataFrame()
    
    df['年月'] = df['日期'].dt.to_period('M')
    
    category_trend = df.groupby(['年月', '类别'])['金额'].sum().reset_index()
    category_trend['年月'] = category_trend['年月'].astype(str)
    
    return category_trend

def get_available_years(df):
    if df.empty:
        return [datetime.now().year]
    
    valid_dates = pd.to_datetime(df['日期'], errors='coerce').dropna()
    if valid_dates.empty:
        return [datetime.now().year]
    
    years = sorted(valid_dates.dt.year.unique(), reverse=True)
    years = [int(year) for year in years if not pd.isna(year)]
    
    if not years:
        return [datetime.now().year]
    
    current_year = datetime.now().year
    
    if current_year not in years:
        years = [current_year] + years
    
    return years
