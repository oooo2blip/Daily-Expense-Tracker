import pandas as pd
import os
import json
from datetime import datetime
from config import CATEGORIES, PAYMENT_METHODS, CURRENCIES

DATA_FILE = 'data/expenses.csv'
BUDGET_FILE = 'data/budget.json'
LEDGERS_FILE = 'data/ledgers.json'
DEFAULT_LEDGER_ID = 'default'
DEFAULT_LEDGER_NAME = '默认账本'

def init_data_dir():
    if not os.path.exists('data'):
        os.makedirs('data')

def init_ledgers():
    """初始化账本列表，确保默认账本存在"""
    init_data_dir()
    if not os.path.exists(LEDGERS_FILE):
        default_ledger = {
            'id': DEFAULT_LEDGER_ID,
            'name': DEFAULT_LEDGER_NAME,
            'created_at': datetime.now().isoformat()
        }
        with open(LEDGERS_FILE, 'w', encoding='utf-8') as f:
            json.dump([default_ledger], f, ensure_ascii=False, indent=2)
    else:
        # 检查默认账本是否存在
        try:
            with open(LEDGERS_FILE, 'r', encoding='utf-8') as f:
                ledgers = json.load(f)
            default_exists = any(ledger['id'] == DEFAULT_LEDGER_ID for ledger in ledgers)
            if not default_exists:
                default_ledger = {
                    'id': DEFAULT_LEDGER_ID,
                    'name': DEFAULT_LEDGER_NAME,
                    'created_at': datetime.now().isoformat()
                }
                ledgers.insert(0, default_ledger)
                save_ledgers(ledgers)
        except Exception as e:
            # 文件读取失败，重新创建默认账本
            default_ledger = {
                'id': DEFAULT_LEDGER_ID,
                'name': DEFAULT_LEDGER_NAME,
                'created_at': datetime.now().isoformat()
            }
            with open(LEDGERS_FILE, 'w', encoding='utf-8') as f:
                json.dump([default_ledger], f, ensure_ascii=False, indent=2)


def load_ledgers():
    """加载账本列表"""
    init_data_dir()
    try:
        with open(LEDGERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        return []


def save_ledgers(ledgers):
    """保存账本列表"""
    init_data_dir()
    with open(LEDGERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(ledgers, f, ensure_ascii=False, indent=2)


def create_ledger(name):
    """创建新账本"""
    ledgers = load_ledgers()
    # 生成唯一的账本ID
    import uuid
    ledger_id = str(uuid.uuid4())[:8]
    new_ledger = {
        'id': ledger_id,
        'name': name,
        'created_at': datetime.now().isoformat()
    }
    ledgers.append(new_ledger)
    save_ledgers(ledgers)
    # 创建对应的CSV文件
    ledger_file = get_ledger_file(ledger_id)
    init_data_dir()
    # 创建空的CSV文件，包含新字段
    df = pd.DataFrame(columns=['日期', '类别', '金额', '币种', '支付方式', '地点', '评分', '感受', '备注'])
    df.to_csv(ledger_file, index=False, encoding='utf-8-sig')
    return new_ledger


def delete_ledger(ledger_id):
    """删除账本"""
    if ledger_id == DEFAULT_LEDGER_ID:
        raise Exception('默认账本不可删除')
    ledgers = load_ledgers()
    ledgers = [ledger for ledger in ledgers if ledger['id'] != ledger_id]
    save_ledgers(ledgers)
    # 删除对应的CSV文件
    ledger_file = get_ledger_file(ledger_id)
    if os.path.exists(ledger_file):
        os.remove(ledger_file)


def get_ledger_file(ledger_id):
    """获取账本对应的CSV文件路径"""
    return f'data/ledger_{ledger_id}.csv'


def get_ledger_name(ledger_id):
    """根据账本ID获取账本名称"""
    ledgers = load_ledgers()
    for ledger in ledgers:
        if ledger['id'] == ledger_id:
            return ledger['name']
    return DEFAULT_LEDGER_NAME

def load_budget():
    """加载预算设置"""
    if os.path.exists(BUDGET_FILE):
        try:
            with open(BUDGET_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_budget(budget_dict):
    """保存预算设置"""
    init_data_dir()
    with open(BUDGET_FILE, 'w', encoding='utf-8') as f:
        json.dump(budget_dict, f, ensure_ascii=False, indent=2)

def load_data(ledger_id=DEFAULT_LEDGER_ID):
    """加载指定账本的数据"""
    init_data_dir()
    ledger_file = get_ledger_file(ledger_id)
    if os.path.exists(ledger_file):
        try:
            df = pd.read_csv(ledger_file, parse_dates=['日期'])
            df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
            df['金额'] = pd.to_numeric(df['金额'], errors='coerce')
            # 兼容旧数据，添加缺失的字段
            required_columns = ['日期', '类别', '金额', '币种', '支付方式', '地点', '评分', '感受', '备注']
            for col in required_columns:
                if col not in df.columns:
                    if col == '币种':
                        df[col] = 'CNY'
                    elif col == '评分':
                        df[col] = 3
                    else:
                        df[col] = ''
            # 确保列顺序正确
            df = df[required_columns]
            return df
        except Exception as e:
            return pd.DataFrame(columns=['日期', '类别', '金额', '币种', '支付方式', '地点', '评分', '感受', '备注'])
    return pd.DataFrame(columns=['日期', '类别', '金额', '币种', '支付方式', '地点', '评分', '感受', '备注'])

def save_data(df, ledger_id=DEFAULT_LEDGER_ID):
    """保存指定账本的数据"""
    init_data_dir()
    ledger_file = get_ledger_file(ledger_id)
    df.to_csv(ledger_file, index=False, encoding='utf-8-sig')

def add_expense(date, category, amount, note='', payment_method='其他',
                ledger_id=DEFAULT_LEDGER_ID, currency='CNY', location='',
                rating=3, feeling=''):
    """添加消费记录到指定账本"""
    df = load_data(ledger_id)
    new_expense = pd.DataFrame({
        '日期': [date],
        '类别': [category],
        '金额': [float(amount)],
        '币种': [currency if currency else 'CNY'],
        '支付方式': [payment_method],
        '地点': [location if location else ''],
        '评分': [int(rating) if rating else 3],
        '感受': [feeling if feeling else ''],
        '备注': [note if note else '']
    })
    df = pd.concat([df, new_expense], ignore_index=True)
    save_data(df, ledger_id)
    return df

def update_expense(index, date, category, amount, note='', payment_method='其他',
                   ledger_id=DEFAULT_LEDGER_ID, currency='CNY', location='',
                   rating=3, feeling=''):
    """更新指定账本的消费记录"""
    df = load_data(ledger_id)
    if 0 <= index < len(df):
        df.loc[index, '日期'] = date
        df.loc[index, '类别'] = category
        df.loc[index, '金额'] = float(amount)
        df.loc[index, '币种'] = currency if currency else 'CNY'
        df.loc[index, '支付方式'] = payment_method
        df.loc[index, '地点'] = location if location else ''
        df.loc[index, '评分'] = int(rating) if rating else 3
        df.loc[index, '感受'] = feeling if feeling else ''
        df.loc[index, '备注'] = note if note else ''
        save_data(df, ledger_id)
    return df

def delete_expense(index, ledger_id=DEFAULT_LEDGER_ID):
    """删除指定账本的消费记录"""
    df = load_data(ledger_id)
    if 0 <= index < len(df):
        df = df.drop(index).reset_index(drop=True)
        save_data(df, ledger_id)
    return df

def import_ledger_data(csv_file, ledger_id):
    """导入数据到指定账本"""
    try:
        imported_df = pd.read_csv(csv_file, parse_dates=['日期'])
        imported_df['日期'] = pd.to_datetime(imported_df['日期'], errors='coerce')
        imported_df['金额'] = pd.to_numeric(imported_df['金额'], errors='coerce')
        required_cols = ['日期', '类别', '金额', '备注', '支付方式']
        if all(col in imported_df.columns for col in required_cols):
            # 加载现有数据
            existing_df = load_data(ledger_id)
            # 合并数据
            combined_df = pd.concat([existing_df, imported_df], ignore_index=True)
            # 保存合并后的数据
            save_data(combined_df, ledger_id)
            return len(imported_df)
        else:
            raise Exception('CSV 文件格式不正确，缺少必要的列')
    except Exception as e:
        raise e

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


def load_category_budgets(year, month):
    """加载指定年月的类别预算设置"""
    budget_data = load_budget()
    key = f"category_budget_{year}_{month}"
    if key in budget_data:
        return budget_data[key]
    return {}


def save_category_budgets(year, month, category_budgets):
    """保存指定年月的类别预算设置"""
    budget_data = load_budget()
    key = f"category_budget_{year}_{month}"
    budget_data[key] = category_budgets
    save_budget(budget_data)


def get_category_expenses(df, year, month):
    """获取指定年月每个类别的消费金额"""
    if df.empty:
        return {}
    
    df = df.copy()
    df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
    df = df.dropna(subset=['日期'])
    
    if df.empty:
        return {}
    
    filtered = df[(df['日期'].dt.year == year) & (df['日期'].dt.month == month)]
    
    if filtered.empty:
        return {}
    
    category_expenses = filtered.groupby('类别')['金额'].sum().to_dict()
    return category_expenses


def check_budget_warnings(df, year, month):
    """检查预算预警状态
    返回: {
        'total': {'used': float, 'budget': float, 'percentage': float, 'warning': bool},
        'categories': {
            '餐饮': {'used': float, 'budget': float, 'percentage': float, 'warning': bool},
            ...
        }
    }
    """
    budget_data = load_budget()
    total_budget_key = f"budget_{year}_{month}"
    total_budget = budget_data.get(total_budget_key, 0)
    
    category_budgets = load_category_budgets(year, month)
    category_expenses = get_category_expenses(df, year, month)
    
    summary = get_monthly_summary(df, year, month)
    total_used = summary['total']
    
    result = {
        'total': {
            'used': total_used,
            'budget': total_budget,
            'percentage': (total_used / total_budget * 100) if total_budget > 0 else 0,
            'warning': total_budget > 0 and total_used > total_budget
        },
        'categories': {}
    }
    
    from config import CATEGORIES
    for category in CATEGORIES:
        budget = category_budgets.get(category, 0)
        used = category_expenses.get(category, 0)
        percentage = (used / budget * 100) if budget > 0 else 0
        result['categories'][category] = {
            'used': used,
            'budget': budget,
            'percentage': percentage,
            'warning': budget > 0 and used > budget
        }
    
    return result
