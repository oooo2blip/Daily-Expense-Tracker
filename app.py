import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date
from config import CATEGORIES, PAYMENT_METHODS, CURRENCIES, RATINGS, COLOR_MAP, CUSTOM_CSS
from data import (
    load_data, save_data, add_expense, update_expense, delete_expense,
    get_monthly_summary, get_trend_data, get_category_trend, get_available_years,
    load_budget, save_budget, load_category_budgets, save_category_budgets,
    check_budget_warnings,
    load_ledgers, create_ledger, delete_ledger, get_ledger_name, import_ledger_data, init_ledgers,
    DEFAULT_LEDGER_ID
)

st.set_page_config(
    page_title="每日消费记录分析",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# 初始化账本列表
init_ledgers()

if 'current_ledger' not in st.session_state:
    st.session_state.current_ledger = DEFAULT_LEDGER_ID
if 'show_add_ledger_modal' not in st.session_state:
    st.session_state.show_add_ledger_modal = False
if 'show_import_ledger_modal' not in st.session_state:
    st.session_state.show_import_ledger_modal = False
if 'df' not in st.session_state:
    st.session_state.df = load_data(st.session_state.current_ledger)
if 'show_add_modal' not in st.session_state:
    st.session_state.show_add_modal = False
if 'editing_index' not in st.session_state:
    st.session_state.editing_index = None
if 'budget_data' not in st.session_state:
    st.session_state.budget_data = load_budget()

st.sidebar.markdown('<div class="glass-sidebar">', unsafe_allow_html=True)
st.sidebar.title("💰 消费记录分析")
st.sidebar.markdown("---")

# 账本管理 - 侧边栏只保留账本管理功能
with st.sidebar.expander("📒 账本管理", expanded=True):
    # 加载账本列表
    ledgers = load_ledgers()
    ledger_options = {ledger['name']: ledger['id'] for ledger in ledgers}
    
    # 下拉选择当前账本
    selected_ledger_name = st.selectbox(
        "选择账本",
        options=list(ledger_options.keys()),
        index=list(ledger_options.values()).index(st.session_state.current_ledger)
    )
    
    # 如果选择了不同的账本，更新当前账本并重新加载数据
    if ledger_options[selected_ledger_name] != st.session_state.current_ledger:
        st.session_state.current_ledger = ledger_options[selected_ledger_name]
        st.session_state.df = load_data(st.session_state.current_ledger)
        st.rerun()
    
    # 显示当前账本名称
    current_ledger_name = get_ledger_name(st.session_state.current_ledger)
    st.markdown(f"**当前账本：** {current_ledger_name}")
    
    # 新建账本按钮
    if st.button("➕ 新建账本", use_container_width=True):
        st.session_state.show_add_ledger_modal = True
    
    # 删除账本按钮（默认账本不可删）
    if st.session_state.current_ledger != DEFAULT_LEDGER_ID:
        if st.button("🗑️ 删除账本", use_container_width=True, type="secondary"):
            if st.session_state.current_ledger != DEFAULT_LEDGER_ID:
                if st.confirm(f"确定要删除账本 '{current_ledger_name}' 吗？此操作不可恢复。"):
                    try:
                        delete_ledger(st.session_state.current_ledger)
                        # 切换到默认账本
                        st.session_state.current_ledger = DEFAULT_LEDGER_ID
                        st.session_state.df = load_data(st.session_state.current_ledger)
                        st.success("账本删除成功")
                        st.rerun()
                    except Exception as e:
                        st.error(f"删除失败：{str(e)}")
    
    # 导入账本按钮
    if st.button("📥 导入账本", use_container_width=True):
        st.session_state.show_import_ledger_modal = True
    
    # 导出账本按钮
    if st.button("📤 导出账本", use_container_width=True):
        csv = st.session_state.df.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label="💾 下载当前账本",
            data=csv,
            file_name=f"{current_ledger_name}_{datetime.now().strftime('%Y%m%d')}.csv",
            mime='text/csv',
            use_container_width=True
        )
    
    # 保存账本按钮
    if st.button("💾 保存账本", use_container_width=True, type="primary"):
        try:
            save_data(st.session_state.df, st.session_state.current_ledger)
            st.success("账本保存成功！")
        except Exception as e:
            st.error(f"保存失败：{str(e)}")



def format_currency(amount):
    return f"¥ {amount:,.2f}"

def show_add_ledger_modal():
    if st.session_state.show_add_ledger_modal:
        with st.form("add_ledger_form"):
            st.markdown("### ➕ 新建账本")
            ledger_name = st.text_input("账本名称", placeholder="请输入账本名称")
            
            col_submit, col_cancel = st.columns([1, 1])
            
            with col_submit:
                submitted = st.form_submit_button("💾 创建", use_container_width=True)
            
            with col_cancel:
                cancel = st.form_submit_button("❌ 取消", use_container_width=True)
            
            if submitted:
                if not ledger_name:
                    st.error("请输入账本名称！")
                else:
                    try:
                        new_ledger = create_ledger(ledger_name)
                        # 切换到新创建的账本
                        st.session_state.current_ledger = new_ledger['id']
                        st.session_state.df = load_data(st.session_state.current_ledger)
                        st.success(f"账本 '{ledger_name}' 创建成功！")
                        st.session_state.show_add_ledger_modal = False
                        st.rerun()
                    except Exception as e:
                        st.error(f"创建失败：{str(e)}")
            
            if cancel:
                st.session_state.show_add_ledger_modal = False
                st.rerun()


def show_import_ledger_modal():
    if st.session_state.show_import_ledger_modal:
        with st.form("import_ledger_form"):
            st.markdown("### 📥 导入账本")
            
            # 选择本地 CSV 文件
            uploaded_file = st.file_uploader("选择 CSV 文件", type=['csv'])
            
            # 选择或创建账本
            ledgers = load_ledgers()
            ledger_options = {ledger['name']: ledger['id'] for ledger in ledgers}
            selected_ledger_name = st.selectbox(
                "选择目标账本",
                options=list(ledger_options.keys()) + ["新建账本"],
                index=0
            )
            
            if selected_ledger_name == "新建账本":
                new_ledger_name = st.text_input("新账本名称", placeholder="请输入新账本名称")
            
            col_submit, col_cancel = st.columns([1, 1])
            
            with col_submit:
                submitted = st.form_submit_button("💾 导入", use_container_width=True)
            
            with col_cancel:
                cancel = st.form_submit_button("❌ 取消", use_container_width=True)
            
            if submitted:
                if not uploaded_file:
                    st.error("请选择 CSV 文件！")
                else:
                    try:
                        if selected_ledger_name == "新建账本":
                            if not new_ledger_name:
                                st.error("请输入新账本名称！")
                            else:
                                # 创建新账本
                                new_ledger = create_ledger(new_ledger_name)
                                ledger_id = new_ledger['id']
                        else:
                            ledger_id = ledger_options[selected_ledger_name]
                        
                        # 导入数据
                        imported_count = import_ledger_data(uploaded_file, ledger_id)
                        # 切换到导入的账本
                        st.session_state.current_ledger = ledger_id
                        st.session_state.df = load_data(st.session_state.current_ledger)
                        st.success(f"成功导入 {imported_count} 条记录到账本 '{get_ledger_name(ledger_id)}'！")
                        st.session_state.show_import_ledger_modal = False
                        st.rerun()
                    except Exception as e:
                        st.error(f"导入失败：{str(e)}")
            
            if cancel:
                st.session_state.show_import_ledger_modal = False
                st.rerun()


def show_add_edit_modal():
    if st.session_state.show_add_modal:
        is_editing = st.session_state.editing_index is not None
        edit_data = None
        
        if is_editing:
            idx = st.session_state.editing_index
            if 0 <= idx < len(st.session_state.df):
                edit_data = st.session_state.df.iloc[idx]
        
        with st.form("add_expense_form"):
            st.markdown(f"### {'📝 编辑记录' if is_editing else '➕ 添加消费记录'}")
            
            col1, col2 = st.columns(2)
            
            with col1:
                if is_editing and edit_data is not None:
                    default_date = edit_data['日期']
                    if isinstance(default_date, pd.Timestamp):
                        default_date = default_date.date()
                    expense_date = st.date_input("日期", value=default_date)
                else:
                    expense_date = st.date_input("日期", value=date.today())
            
            with col2:
                if is_editing and edit_data is not None:
                    expense_category = st.selectbox("类别", CATEGORIES, index=CATEGORIES.index(edit_data['类别']) if edit_data['类别'] in CATEGORIES else 0)
                else:
                    expense_category = st.selectbox("类别", CATEGORIES)
            
            col3, col4 = st.columns(2)
            
            with col3:
                if is_editing and edit_data is not None:
                    expense_amount = st.number_input("金额", min_value=0.0, value=float(edit_data['金额']), step=0.01, format="%.2f")
                else:
                    expense_amount = st.number_input("金额", min_value=0.0, value=0.0, step=0.01, format="%.2f")
            
            with col4:
                if is_editing and edit_data is not None and '币种' in edit_data:
                    expense_currency = st.selectbox("币种", CURRENCIES, index=CURRENCIES.index(edit_data['币种']) if edit_data['币种'] in CURRENCIES else 0)
                else:
                    expense_currency = st.selectbox("币种", CURRENCIES, index=0)
            
            col5, col6 = st.columns(2)
            
            with col5:
                if is_editing and edit_data is not None:
                    expense_payment = st.selectbox("支付方式", PAYMENT_METHODS, index=PAYMENT_METHODS.index(edit_data['支付方式']) if edit_data['支付方式'] in PAYMENT_METHODS else 0)
                else:
                    expense_payment = st.selectbox("支付方式", PAYMENT_METHODS)
            
            with col6:
                if is_editing and edit_data is not None and '地点' in edit_data:
                    expense_location = st.text_input("消费地点", value=str(edit_data['地点']) if pd.notna(edit_data['地点']) else "", placeholder="例如：XX餐厅、XX超市...")
                else:
                    expense_location = st.text_input("消费地点", placeholder="例如：XX餐厅、XX超市...")
            
            col7, col8 = st.columns(2)
            
            with col7:
                if is_editing and edit_data is not None and '评分' in edit_data:
                    rating_value = int(edit_data['评分']) if pd.notna(edit_data['评分']) and edit_data['评分'] in RATINGS else 3
                    expense_rating = st.selectbox("消费评分 (1-5星)", RATINGS, index=RATINGS.index(rating_value), format_func=lambda x: "⭐" * x)
                else:
                    expense_rating = st.selectbox("消费评分 (1-5星)", RATINGS, index=2, format_func=lambda x: "⭐" * x)
            
            with col8:
                if is_editing and edit_data is not None and '感受' in edit_data:
                    expense_feeling = st.text_input("消费感受", value=str(edit_data['感受']) if pd.notna(edit_data['感受']) else "", placeholder="满意、一般、不满意...")
                else:
                    expense_feeling = st.text_input("消费感受", placeholder="满意、一般、不满意...")
            
            expense_note = st.text_area("备注", value=edit_data['备注'] if is_editing and edit_data is not None else "", placeholder="添加备注信息...")
            
            col_submit, col_cancel = st.columns([1, 1])
            
            with col_submit:
                submitted = st.form_submit_button("💾 保存记录", use_container_width=True)
            
            with col_cancel:
                cancel = st.form_submit_button("❌ 取消", use_container_width=True)
            
            if submitted:
                if expense_amount <= 0:
                    st.error("请输入有效金额！")
                else:
                    if is_editing:
                        st.session_state.df = update_expense(
                            st.session_state.editing_index,
                            expense_date,
                            expense_category,
                            expense_amount,
                            expense_note,
                            expense_payment,
                            st.session_state.current_ledger,
                            currency=expense_currency,
                            location=expense_location,
                            rating=expense_rating,
                            feeling=expense_feeling
                        )
                        st.success("记录更新成功！")
                    else:
                        st.session_state.df = add_expense(
                            expense_date,
                            expense_category,
                            expense_amount,
                            expense_note,
                            expense_payment,
                            st.session_state.current_ledger,
                            currency=expense_currency,
                            location=expense_location,
                            rating=expense_rating,
                            feeling=expense_feeling
                        )
                        st.success("记录添加成功！")
                    st.session_state.show_add_modal = False
                    st.session_state.editing_index = None
                    st.rerun()
            
            if cancel:
                st.session_state.show_add_modal = False
                st.session_state.editing_index = None
                st.rerun()

def show_overview():
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("📊 消费概览")
    
    # 时间筛选和预算设置 - 放在主内容区顶部
    col_time1, col_time2, col_budget = st.columns(3)
    
    # 使用 session_state 存储当前选择的年月
    if 'selected_year' not in st.session_state:
        st.session_state.selected_year = datetime.now().year
    if 'selected_month' not in st.session_state:
        st.session_state.selected_month = datetime.now().month
    if 'selected_budget' not in st.session_state:
        st.session_state.selected_budget = 3000.0
    
    with col_time1:
        df = st.session_state.df
        available_years = get_available_years(df)
        selected_year = st.selectbox("选择年份", available_years, 
                                     index=available_years.index(st.session_state.selected_year) if st.session_state.selected_year in available_years else 0,
                                     key='overview_year')
        st.session_state.selected_year = selected_year
    
    with col_time2:
        selected_month = st.selectbox("选择月份", range(1, 13), 
                                      index=st.session_state.selected_month - 1,
                                      key='overview_month')
        st.session_state.selected_month = selected_month
    
    with col_budget:
        budget_key = f"budget_{selected_year}_{selected_month}"
        if budget_key not in st.session_state.budget_data:
            st.session_state.budget_data[budget_key] = 3000.0
        
        budget = st.number_input(
            "月度预算", 
            min_value=0.0, 
            value=st.session_state.budget_data[budget_key], 
            step=100.0, 
            format="%.2f",
            key='overview_budget'
        )
        if budget != st.session_state.budget_data.get(budget_key):
            st.session_state.budget_data[budget_key] = budget
            save_budget(st.session_state.budget_data)
    
    summary = get_monthly_summary(st.session_state.df, selected_year, selected_month)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-value">{format_currency(summary['total'])}</div>
            <div class="kpi-label">本月总消费</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        daily_avg = summary['total'] / 30 if summary['total'] > 0 else 0
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-value">{format_currency(daily_avg)}</div>
            <div class="kpi-label">日均消费</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-value">{summary['count']}</div>
            <div class="kpi-label">消费笔数</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        max_category = summary['category_summary'].iloc[0]['类别'] if not summary['category_summary'].empty else "无数据"
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-value">{max_category}</div>
            <div class="kpi-label">最大消费类别</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Budget Progress Bar
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("💰 预算进度")
    
    budget_key = f"budget_{selected_year}_{selected_month}"
    budget = st.session_state.budget_data.get(budget_key, st.session_state.selected_budget)
    total_expense = summary['total']
    
    if budget > 0:
        budget_percentage = min((total_expense / budget) * 100, 100)
    else:
        budget_percentage = 0
    
    # Determine color based on budget usage
    if budget_percentage < 70:
        progress_color = "#4CAF50"  # Green
    elif budget_percentage < 90:
        progress_color = "#FFC107"  # Yellow
    else:
        progress_color = "#F44336"  # Red
    
    # Custom progress bar with color
    st.markdown(f"""
    <div style="width: 100%; background-color: #e0e0e0; border-radius: 10px; height: 20px; overflow: hidden;">
        <div style="width: {budget_percentage}%; background-color: {progress_color}; height: 100%; border-radius: 10px; transition: width 0.5s ease;"></div>
    </div>
    <div style="display: flex; justify-content: space-between; margin-top: 8px; font-size: 14px;">
        <span>已用: {format_currency(total_expense)}</span>
        <span>预算: {format_currency(budget)}</span>
        <span style="font-weight: 600; color: {progress_color};">{budget_percentage:.1f}%</span>
    </div>
    """, unsafe_allow_html=True)
    
    # Over-budget warning
    if total_expense > budget:
        st.error(f"⚠️ 已超支 {format_currency(total_expense - budget)}")
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 类别预算设置和预警
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("📊 类别预算管理")
    
    # 加载或初始化类别预算
    category_budgets = load_category_budgets(selected_year, selected_month)
    category_expenses = {}
    if not summary['category_summary'].empty:
        category_expenses = dict(zip(summary['category_summary']['类别'], summary['category_summary']['金额']))
    
    # 显示类别预算设置
    with st.expander("⚙️ 设置类别预算", expanded=False):
        st.markdown("#### 为每个类别设置独立预算")
        cols_per_row = 2
        for i in range(0, len(CATEGORIES), cols_per_row):
            row_categories = CATEGORIES[i:i+cols_per_row]
            cols = st.columns(cols_per_row)
            for j, cat in enumerate(row_categories):
                with cols[j]:
                    current_budget = category_budgets.get(cat, 0.0)
                    new_budget = st.number_input(
                        f"{cat} 预算",
                        min_value=0.0,
                        value=float(current_budget),
                        step=50.0,
                        format="%.2f",
                        key=f"cat_budget_{cat}"
                    )
                    if new_budget != current_budget:
                        category_budgets[cat] = new_budget
                        save_category_budgets(selected_year, selected_month, category_budgets)
        
        if st.button("💾 保存所有类别预算", use_container_width=True):
            save_category_budgets(selected_year, selected_month, category_budgets)
            st.success("类别预算已保存！")
    
    # 显示各类别预算使用情况
    st.markdown("#### 各类别预算使用情况")
    
    budget_warnings = []
    has_budgets = any(category_budgets.values())
    
    if has_budgets:
        for cat in CATEGORIES:
            cat_budget = category_budgets.get(cat, 0)
            cat_used = category_expenses.get(cat, 0)
            
            if cat_budget > 0:
                col1, col2, col3 = st.columns([2, 3, 1])
                
                with col1:
                    st.markdown(f"**{cat}**")
                
                with col2:
                    cat_percentage = min((cat_used / cat_budget) * 100, 100) if cat_budget > 0 else 0
                    
                    if cat_percentage < 70:
                        cat_color = "#4CAF50"
                    elif cat_percentage < 90:
                        cat_color = "#FFC107"
                    else:
                        cat_color = "#F44336"
                    
                    st.markdown(f"""
                    <div style="width: 100%; background-color: #e0e0e0; border-radius: 8px; height: 16px; overflow: hidden;">
                        <div style="width: {cat_percentage}%; background-color: {cat_color}; height: 100%; border-radius: 8px; transition: width 0.3s ease;"></div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with col3:
                    remaining = cat_budget - cat_used
                    if remaining >= 0:
                        st.markdown(f"<span style='color:#4CAF50;'>剩余: ¥{remaining:,.2f}</span>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"<span style='color:#F44336;'>超支: ¥{abs(remaining):,.2f}</span>", unsafe_allow_html=True)
                        budget_warnings.append(f"{cat}: 超支 ¥{abs(remaining):,.2f}")
                
                st.markdown(f"<div style='font-size:12px; color:#6c757d; margin-bottom:1rem;'>已用: ¥{cat_used:,.2f} / 预算: ¥{cat_budget:,.2f} ({cat_percentage:.1f}%)</div>", unsafe_allow_html=True)
    else:
        st.info("尚未设置任何类别预算，请点击上方「设置类别预算」进行配置。")
    
    # 超支预警提醒
    if budget_warnings:
        st.markdown('<div class="glass-card" style="background-color: rgba(244, 67, 54, 0.1); border: 1px solid rgba(244, 67, 54, 0.3);">', unsafe_allow_html=True)
        st.markdown("### ⚠️ 超支预警")
        for warning in budget_warnings:
            st.error(f"• {warning}")
        st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    if not summary['daily_summary'].empty:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("📈 每日消费趋势")
        
        fig_daily = px.line(
            summary['daily_summary'],
            x='日期',
            y='金额',
            markers=True,
            color_discrete_sequence=['#667eea'],
            template='plotly_white'
        )
        
        fig_daily.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(family='Inter, Microsoft YaHei, sans-serif'),
            xaxis=dict(showgrid=True, gridcolor='rgba(200,200,200,0.3)'),
            yaxis=dict(showgrid=True, gridcolor='rgba(200,200,200,0.3)', tickprefix='¥ ')
        )
        
        st.plotly_chart(fig_daily, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    if not summary['category_summary'].empty:
        col_cat, col_pay = st.columns(2)
        
        with col_cat:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("🏷️ 类别分布")
            
            fig_cat = px.pie(
                summary['category_summary'],
                values='金额',
                names='类别',
                color='类别',
                color_discrete_map=COLOR_MAP,
                hole=0.4,
                template='plotly_white'
            )
            
            fig_cat.update_traces(textposition='inside', textinfo='percent+label')
            fig_cat.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                font=dict(family='Inter, Microsoft YaHei, sans-serif'),
                legend=dict(orientation="h", yanchor="bottom", y=-0.1, xanchor="center", x=0.5)
            )
            
            st.plotly_chart(fig_cat, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col_pay:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("💳 支付方式分布")
            
            fig_pay = px.bar(
                summary['payment_summary'],
                x='支付方式',
                y='金额',
                color='支付方式',
                color_discrete_sequence=px.colors.qualitative.Pastel,
                template='plotly_white',
                text_auto='.2s'
            )
            
            fig_pay.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                font=dict(family='Inter, Microsoft YaHei, sans-serif'),
                xaxis=dict(showgrid=False),
                yaxis=dict(showgrid=True, gridcolor='rgba(200,200,200,0.3)', tickprefix='¥ '),
                showlegend=False
            )
            
            st.plotly_chart(fig_pay, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
    
    if not summary['category_summary'].empty:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("📋 类别详情")
        
        display_df = summary['category_summary'].copy()
        display_df['金额'] = display_df['金额'].apply(lambda x: f"¥ {x:,.2f}")
        display_df['占比'] = display_df['占比'].apply(lambda x: f"{x*100:.1f}%")
        
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                '类别': st.column_config.TextColumn('类别', width='medium'),
                '金额': st.column_config.TextColumn('金额', width='medium'),
                '占比': st.column_config.TextColumn('占比', width='small')
            }
        )
        st.markdown('</div>', unsafe_allow_html=True)

def show_trend():
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("📈 消费趋势分析")
    
    trend_data = get_trend_data(st.session_state.df, months=12)
    
    if trend_data.empty:
        st.info("暂无足够的数据进行趋势分析")
        st.markdown('</div>', unsafe_allow_html=True)
        return
    
    fig_trend = px.line(
        trend_data,
        x='年月',
        y='金额',
        markers=True,
        color_discrete_sequence=['#667eea'],
        template='plotly_white'
    )
    
    fig_trend.update_layout(
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Inter, Microsoft YaHei, sans-serif'),
        xaxis=dict(showgrid=True, gridcolor='rgba(200,200,200,0.3)'),
        yaxis=dict(showgrid=True, gridcolor='rgba(200,200,200,0.3)', tickprefix='¥ ')
    )
    
    st.plotly_chart(fig_trend, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)
    
    category_trend = get_category_trend(st.session_state.df)
    
    if not category_trend.empty:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("🏷️ 各类别消费趋势")
        
        fig_cat_trend = px.line(
            category_trend,
            x='年月',
            y='金额',
            color='类别',
            color_discrete_map=COLOR_MAP,
            markers=True,
            template='plotly_white'
        )
        
        fig_cat_trend.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(family='Inter, Microsoft YaHei, sans-serif'),
            xaxis=dict(showgrid=True, gridcolor='rgba(200,200,200,0.3)'),
            yaxis=dict(showgrid=True, gridcolor='rgba(200,200,200,0.3)', tickprefix='¥ '),
            legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
        )
        
        st.plotly_chart(fig_cat_trend, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("📊 累计消费趋势（堆叠图）")
        
        fig_stack = px.area(
            category_trend,
            x='年月',
            y='金额',
            color='类别',
            color_discrete_map=COLOR_MAP,
            template='plotly_white'
        )
        
        fig_stack.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(family='Inter, Microsoft YaHei, sans-serif'),
            xaxis=dict(showgrid=True, gridcolor='rgba(200,200,200,0.3)'),
            yaxis=dict(showgrid=True, gridcolor='rgba(200,200,200,0.3)', tickprefix='¥ '),
            legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
        )
        
        st.plotly_chart(fig_stack, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

def show_structure():
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("🏗️ 消费结构分析")
    
    # 时间筛选
    col_time1, col_time2 = st.columns(2)
    
    with col_time1:
        available_years = get_available_years(st.session_state.df)
        selected_year = st.selectbox("选择年份", available_years, 
                                     index=available_years.index(st.session_state.selected_year) if st.session_state.selected_year in available_years else 0,
                                     key='structure_year')
        st.session_state.selected_year = selected_year
    
    with col_time2:
        selected_month = st.selectbox("选择月份", range(1, 13), 
                                      index=st.session_state.selected_month - 1,
                                      key='structure_month')
        st.session_state.selected_month = selected_month
    
    summary = get_monthly_summary(st.session_state.df, selected_year, selected_month)
    
    if summary['category_summary'].empty:
        st.info("暂无数据")
        st.markdown('</div>', unsafe_allow_html=True)
        return
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("🍰 类别构成（环形图）")
        
        fig_donut = px.pie(
            summary['category_summary'],
            values='金额',
            names='类别',
            color='类别',
            color_discrete_map=COLOR_MAP,
            hole=0.5,
            template='plotly_white'
        )
        
        fig_donut.update_traces(textposition='outside', textinfo='label+percent')
        fig_donut.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(family='Inter, Microsoft YaHei, sans-serif'),
            showlegend=False
        )
        
        st.plotly_chart(fig_donut, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("📊 类别排名")
        
        ranked_df = summary['category_summary'].sort_values('金额', ascending=True)
        
        fig_rank = px.bar(
            ranked_df,
            y='类别',
            x='金额',
            color='类别',
            color_discrete_map=COLOR_MAP,
            orientation='h',
            template='plotly_white',
            text_auto='.2s'
        )
        
        fig_rank.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(family='Inter, Microsoft YaHei, sans-serif'),
            xaxis=dict(showgrid=True, gridcolor='rgba(200,200,200,0.3)', tickprefix='¥ '),
            yaxis=dict(showgrid=False),
            showlegend=False
        )
        
        st.plotly_chart(fig_rank, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("🎯 消费热力分布")
    
    df = st.session_state.df.copy()
    if not df.empty:
        df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
        df = df.dropna(subset=['日期'])
        if not df.empty:
            df['星期'] = df['日期'].dt.day_name()
            df['小时'] = df['日期'].dt.hour
            
            heatmap_data = df.groupby(['星期', '小时'])['金额'].sum().reset_index()
        else:
            heatmap_data = pd.DataFrame()
    else:
        heatmap_data = pd.DataFrame()
    
    if not heatmap_data.empty:
        
        week_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        week_cn = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
        
        fig_heatmap = px.density_heatmap(
            heatmap_data,
            x='小时',
            y='星期',
            z='金额',
            color_continuous_scale='RdBu_r',
            template='plotly_white'
        )
        
        fig_heatmap.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(family='Inter, Microsoft YaHei, sans-serif'),
            yaxis=dict(categoryorder='array', categoryarray=week_order, ticktext=week_cn)
        )
        
        st.plotly_chart(fig_heatmap, use_container_width=True)
    else:
        st.info("暂无足够的数据生成热力图")
    
    st.markdown('</div>', unsafe_allow_html=True)

def show_details():
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("📋 消费明细管理")
    
    df = st.session_state.df.copy()
    
    if df.empty:
        st.info("暂无消费记录，点击侧边栏的「快速记账」添加第一条记录吧！")
        st.markdown('</div>', unsafe_allow_html=True)
        return
    
    df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
    df = df.sort_values('日期', ascending=False).reset_index(drop=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        filter_category = st.multiselect("筛选类别", CATEGORIES, default=[])
    
    with col2:
        filter_payment = st.multiselect("筛选支付方式", PAYMENT_METHODS, default=[])
    
    with col3:
        search_note = st.text_input("搜索备注", placeholder="输入关键词搜索...")
    
    if filter_category:
        df = df[df['类别'].isin(filter_category)]
    
    if filter_payment:
        df = df[df['支付方式'].isin(filter_payment)]
    
    if search_note:
        df = df[df['备注'].str.contains(search_note, case=False, na=False)]
    
    display_df = df.copy()
    display_df['日期'] = display_df['日期'].astype(str)
    display_df['金额'] = display_df.apply(lambda row: f"{row['币种']} {row['金额']:,.2f}" if '币种' in row and row['币种'] else f"¥ {row['金额']:,.2f}", axis=1)
    
    if '评分' in display_df.columns:
        display_df['评分'] = display_df['评分'].apply(lambda x: "⭐" * int(x) if pd.notna(x) and int(x) in RATINGS else "")
    
    columns_to_show = ['日期', '类别', '金额', '支付方式']
    if '币种' in display_df.columns:
        columns_to_show.append('币种')
    if '地点' in display_df.columns:
        columns_to_show.append('地点')
    if '评分' in display_df.columns:
        columns_to_show.append('评分')
    if '感受' in display_df.columns:
        columns_to_show.append('感受')
    columns_to_show.append('备注')
    
    display_df = display_df[[col for col in columns_to_show if col in display_df.columns]]
    
    st.markdown(f"共 **{len(display_df)}** 条记录")
    
    column_config = {
        '日期': st.column_config.TextColumn('日期', width='small'),
        '类别': st.column_config.TextColumn('类别', width='small'),
        '金额': st.column_config.TextColumn('金额', width='small'),
        '支付方式': st.column_config.TextColumn('支付方式', width='small'),
        '备注': st.column_config.TextColumn('备注', width='medium')
    }
    
    if '币种' in display_df.columns:
        column_config['币种'] = st.column_config.TextColumn('币种', width='small')
    if '地点' in display_df.columns:
        column_config['地点'] = st.column_config.TextColumn('地点', width='small')
    if '评分' in display_df.columns:
        column_config['评分'] = st.column_config.TextColumn('评分', width='small')
    if '感受' in display_df.columns:
        column_config['感受'] = st.column_config.TextColumn('感受', width='small')
    
    event = st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config=column_config,
        selection_mode="single-row",
        on_select="rerun"
    )
    
    if event.selection.rows:
        selected_idx = event.selection.rows[0]
        original_idx = df.index[selected_idx]
        
        col_edit, col_delete = st.columns(2)
        
        with col_edit:
            if st.button("✏️ 编辑此记录", use_container_width=True):
                st.session_state.editing_index = original_idx
                st.session_state.show_add_modal = True
                st.rerun()
        
        with col_delete:
            if st.button("🗑️ 删除此记录", use_container_width=True, type="secondary"):
                st.session_state.df = delete_expense(original_idx, st.session_state.current_ledger)
                st.success("记录已删除")
                st.rerun()
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("📥 数据导出")
    
    col_export, col_import = st.columns(2)
    
    with col_export:
        csv = df.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label="📥 导出为 CSV",
            data=csv,
            file_name=f"消费记录_{datetime.now().strftime('%Y%m%d')}.csv",
            mime='text/csv',
            use_container_width=True
        )
    
    with col_import:
        uploaded_file = st.file_uploader("📤 导入 CSV 文件", type=['csv'])
        if uploaded_file is not None:
            try:
                imported_df = pd.read_csv(uploaded_file, parse_dates=['日期'])
                imported_df['日期'] = pd.to_datetime(imported_df['日期'], errors='coerce')
                imported_df['金额'] = pd.to_numeric(imported_df['金额'], errors='coerce')
                required_cols = ['日期', '类别', '金额', '备注', '支付方式']
                if all(col in imported_df.columns for col in required_cols):
                    st.session_state.df = pd.concat([st.session_state.df, imported_df], ignore_index=True)
                    save_data(st.session_state.df, st.session_state.current_ledger)
                    st.success(f"成功导入 {len(imported_df)} 条记录")
                    st.rerun()
                else:
                    st.error("CSV 文件格式不正确，缺少必要的列")
            except Exception as e:
                st.error(f"导入失败: {str(e)}")
    
    st.markdown('</div>', unsafe_allow_html=True)

def main():
    show_add_ledger_modal()
    show_import_ledger_modal()
    show_add_edit_modal()
    
    # 在网页顶部显示当前账本名称
    current_ledger_name = get_ledger_name(st.session_state.current_ledger)
    st.markdown(f"### 当前账本： {current_ledger_name}")
    
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "🏠 消费概览",
        "📈 趋势分析",
        "🏗️ 结构分析",
        "📋 明细管理",
        "📅 日历视图",
        "➕ 快速记账"
    ])
    
    with tab1:
        show_overview()
    
    with tab2:
        show_trend()
    
    with tab3:
        show_structure()
    
    with tab4:
        show_details()
    
    with tab5:
        show_calendar()
    
    with tab6:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("➕ 快速记账")
        
        with st.form("quick_add_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            
            with col1:
                q_date = st.date_input("日期", value=date.today())
                q_category = st.selectbox("类别", CATEGORIES, key='quick_category')
            
            with col2:
                q_amount = st.number_input("金额", min_value=0.0, value=0.0, step=0.01, format="%.2f", key='quick_amount')
                q_payment = st.selectbox("支付方式", PAYMENT_METHODS, key='quick_payment')
            
            q_note = st.text_input("备注", placeholder="添加备注（可选）", key='quick_note')
            
            submitted = st.form_submit_button("💾 保存记录", use_container_width=True)
            
            if submitted:
                if q_amount <= 0:
                    st.error("请输入有效金额！")
                else:
                    st.session_state.df = add_expense(
                        q_date,
                        q_category,
                        q_amount,
                        q_note,
                        q_payment,
                        st.session_state.current_ledger
                    )
                    st.success("记录添加成功！")
                    st.rerun()
        
        st.markdown('</div>', unsafe_allow_html=True)

def show_calendar():
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    st.subheader("📅 日历视图")
    
    # Get available years
    df = st.session_state.df
    available_years = get_available_years(df)
    
    col1, col2 = st.columns(2)
    with col1:
        cal_year = st.selectbox("选择年份", available_years, index=0)
    with col2:
        cal_month = st.selectbox("选择月份", range(1, 13), index=datetime.now().month - 1)
    
    # Prepare data for calendar heatmap
    df = st.session_state.df.copy()
    
    if not df.empty:
        # Ensure date column is datetime type
        df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
        df = df.dropna(subset=['日期'])
        
        # Step 1: Filter DataFrame based on selected year and month from sidebar
        mask = (df['日期'].dt.year == cal_year) & (df['日期'].dt.month == cal_month)
        monthly_data = df[mask]
        
        # Step 2: Create a complete list of days for the selected month
        import calendar
        num_days = calendar.monthrange(cal_year, cal_month)[1]
        all_days = pd.date_range(start=f'{cal_year}-{cal_month:02d}-01', periods=num_days, freq='D')
        all_days_df = pd.DataFrame({'日期': all_days})
        
        # Step 3: Group by date if there's data
        if not monthly_data.empty:
            daily_data = monthly_data.groupby('日期').agg({
                '金额': 'sum',
                '类别': 'count'
            }).reset_index()
            daily_data.columns = ['日期', '总金额', '笔数']
            
            # Merge with all days to include missing dates
            daily_data = pd.merge(all_days_df, daily_data, on='日期', how='left').fillna(0)
        else:
            # No data for this month, create empty dataframe
            daily_data = all_days_df.copy()
            daily_data['总金额'] = 0
            daily_data['笔数'] = 0
        
        # Step 4: Extract day of month (1-31)
        daily_data['日'] = daily_data['日期'].dt.day
        
        # Step 5: Extract week day in ISO format (1=Monday, 7=Sunday)
        daily_data['星期'] = daily_data['日期'].dt.isocalendar()['day']
        
        # Step 6: Create calendar heatmap using go.Heatmap for precise control
        # Build 7x31 matrix (7 weekdays x 31 days max)
        import numpy as np
        
        # Initialize empty matrix
        z_matrix = np.zeros((7, 31))
        hover_text = [[f'日期: {d}日<br>星期: {w}<br>消费金额: ¥0.00<br>笔数: 0' 
                       for d in range(1, 32)] for w in range(1, 8)]
        
        # Fill matrix with actual data
        for _, row in daily_data.iterrows():
            day = int(row['日']) - 1  # 0-indexed for matrix
            weekday = int(row['星期']) - 1  # 0-indexed (0=Monday)
            if 0 <= day < 31 and 0 <= weekday < 7:
                z_matrix[weekday, day] = row['总金额']
                hover_text[weekday][day] = (f'日期: {int(row["日"])}日<br>'
                                           f'星期: {int(row["星期"])}<br>'
                                           f'消费金额: ¥{row["总金额"]:.2f}<br>'
                                           f'笔数: {int(row["笔数"])}')
        
        # Create heatmap with go.Heatmap for precise x/y control
        fig = go.Figure(data=go.Heatmap(
            z=z_matrix,
            x=list(range(1, 32)),  # 1-31
            y=list(range(1, 8)),   # 1-7 (Mon-Sun)
            colorscale='YlOrRd',
            showscale=True,
            colorbar=dict(
                title=dict(text='消费金额', side='right', font=dict(size=12)),
                tickformat='¥,.0f'
            ),
            hoverinfo='text',
            text=hover_text,
            hoverongaps=False
        ))
        
        # Step 7: Update layout - strict 1-31 dates and 1-7 weekdays
        # Add grid lines as shapes for dashed effect
        shapes = []
        # Vertical lines (between days)
        for i in range(1, 32):
            shapes.append(dict(
                type='line',
                x0=i+0.5, x1=i+0.5,
                y0=0.5, y1=7.5,
                line=dict(color='rgba(100,100,100,0.2)', width=1, dash='dot')
            ))
        # Horizontal lines (between weekdays)
        for i in range(1, 8):
            shapes.append(dict(
                type='line',
                x0=0.5, x1=31.5,
                y0=i+0.5, y1=i+0.5,
                line=dict(color='rgba(100,100,100,0.2)', width=1, dash='dot')
            ))
        
        fig.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(family='Inter, Microsoft YaHei, sans-serif'),
            shapes=shapes,
            xaxis=dict(
                title='日期',
                showgrid=False, 
                tickmode='linear',
                tick0=1,
                dtick=1,
                range=[0.5, 31.5],
                fixedrange=True,
                constrain='domain'
            ),
            yaxis=dict(
                title='星期',
                showgrid=False, 
                tickmode='array',
                tickvals=[1, 2, 3, 4, 5, 6, 7],
                ticktext=['周一', '周二', '周三', '周四', '周五', '周六', '周日'],
                range=[0.5, 7.5],
                fixedrange=True,
                autorange='reversed'  # 周日在下方
            ),
            dragmode=False
        )
        
        st.plotly_chart(
            fig, 
            use_container_width=True,
            config={
                'staticPlot': True,
                'displayModeBar': False
            }
        )
        
        # Summary statistics
        st.markdown('<div class="glass-card" style="margin-top: 1.5rem;">', unsafe_allow_html=True)
        st.subheader("📊 本月统计")
        
        total_amount = daily_data['总金额'].sum()
        total_count = daily_data['笔数'].sum()
        avg_daily = total_amount / len(daily_data) if len(daily_data) > 0 else 0
        
        col_stats1, col_stats2, col_stats3 = st.columns(3)
        
        with col_stats1:
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-value">{format_currency(total_amount)}</div>
                <div class="kpi-label">本月总消费</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col_stats2:
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-value">{total_count}</div>
                <div class="kpi-label">消费笔数</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col_stats3:
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-value">{format_currency(avg_daily)}</div>
                <div class="kpi-label">日均消费</div>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.info("暂无消费记录，点击侧边栏的「快速记账」添加第一条记录吧！")
    
    st.markdown('</div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()
