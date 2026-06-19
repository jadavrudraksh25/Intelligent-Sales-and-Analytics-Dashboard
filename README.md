# Intelligent Sales Analytics Dashboard

A fully functional interactive sales analytics dashboard built with **Python**, **Streamlit**, and **Plotly**. This project unveils business trends and key metrics to support data-driven decision-making.

## 📊 Features
- **Session-Based Authentication**: Secure login for dashboard access.
- **Global Filters**: Dynamic filtering by Region, Category, Salesperson, and Date Range.
- **Interactive KPIs**: Total Revenue, Profit, Margin, and Growth.
- **Multi-Level Dashboard**:
  - **Overview**: Time series trends, regional performance, and category distributions.
  - **Advanced Analytics**: Discount impact, profitability analysis, and correlation studies.
  - **Performance Rankings**: Tabular views of top and bottom performers.
- **Report Generation**: Exportable monthly, regional, and category-level summaries.

## 🛠 Tech Stack
- **Framework**: Streamlit
- **Visualization**: Plotly, Matplotlib, Seaborn
- **Data Engineering**: Pandas, Numpy

## 🚀 How to Run

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Application**:
   ```bash
   streamlit run financial_app.py
   ```

3. **Login Credentials**:
   - **Username**: `admin` | **Password**: `1234`
   - **Username**: `manager` | **Password**: `sales123`

## 📂 Project Structure
- `app.py`: Main entry point and UI layout.
- `utils.py`: Data cleaning, business logic, and charting functions.
- `auth.py`: Session management and authentication logic.
- `requirements.txt`: Project dependencies.
- `Supermart Grocery Sales - Retail Analytics Dataset.csv`: Source dataset.
