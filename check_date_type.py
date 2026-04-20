import pandas as pd
import os
from datetime import datetime
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data import load_data, add_expense, save_data

print("=== 日期列类型检查 ===")

# 1. 检查当前数据
print("1. 检查当前数据文件...")
df = load_data()
print(f"数据框形状: {df.shape}")
print(f"数据框列: {df.columns.tolist()}")

if not df.empty:
    print(f"\n日期列类型: {df['日期'].dtype}")
    print(f"日期列前5个值: {df['日期'].head().tolist()}")
    
    # 检查是否有 NaT 值
    nat_count = df['日期'].isna().sum()
    print(f"\nNaT 值数量: {nat_count}")
    
    # 检查有效的日期值
    valid_dates = df['日期'].dropna()
    if not valid_dates.empty:
        print(f"\n有效日期值类型: {valid_dates.dtype}")
        print(f"有效日期值示例: {valid_dates.head().tolist()}")
else:
    print("\n数据框为空，创建测试数据...")
    
    # 创建测试数据
    test_date = datetime.now()
    print(f"测试日期: {test_date}")
    print(f"测试日期类型: {type(test_date)}")
    
    # 添加测试数据
    test_df = add_expense(
        date=test_date,
        category='餐饮',
        amount=50.0,
        note='测试',
        payment_method='微信'
    )
    
    print(f"\n添加测试数据后:")
    print(f"数据框形状: {test_df.shape}")
    print(f"日期列类型: {test_df['日期'].dtype}")
    print(f"日期列值: {test_df['日期'].tolist()}")

# 2. 检查 load_data 函数
print("\n2. 检查 load_data 函数...")
df = load_data()
print(f"load_data 返回的日期列类型: {df['日期'].dtype}")

# 3. 检查数据文件内容
print("\n3. 检查数据文件内容...")
data_file = 'data/expenses.csv'
if os.path.exists(data_file):
    with open(data_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    print(f"数据文件行数: {len(lines)}")
    print("前5行内容:")
    for i, line in enumerate(lines[:5]):
        print(f"  {i+1}: {line.strip()}")
else:
    print("数据文件不存在")

print("\n=== 检查完成 ===")
