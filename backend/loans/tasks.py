from celery import shared_task
import pandas as pd
import os
from .models import Customer, Loan
from .credit_utils import calculate_approved_limit
from datetime import datetime

@shared_task
def ingest_excel_files():
    data_dir = '/data'
    cust_file = os.path.join(data_dir, 'customer_data.xlsx')
    loan_file = os.path.join(data_dir, 'loan_data.xlsx')
    if os.path.exists(cust_file):
        try:
            df = pd.read_excel(cust_file)
            for _, row in df.iterrows():
                # expected columns: customer_id, first_name, last_name, phone_number, monthly_salary, approved_limit, current_debt
                # create or update by customer_id if present
                cid = row.get('customer_id') or None
                if cid and not pd.isna(cid):
                    obj, _ = Customer.objects.update_or_create(customer_id=int(cid), defaults={
                        'first_name': row.get('first_name',''),
                        'last_name': row.get('last_name',''),
                        'phone_number': str(row.get('phone_number','')),
                        'monthly_salary': float(row.get('monthly_salary') or 0),
                        'approved_limit': float(row.get('approved_limit') or calculate_approved_limit(float(row.get('monthly_salary') or 0))),
                        'current_debt': float(row.get('current_debt') or 0)
                    })
                else:
                    Customer.objects.create(
                        first_name=row.get('first_name',''),
                        last_name=row.get('last_name',''),
                        phone_number=str(row.get('phone_number','')),
                        monthly_salary=float(row.get('monthly_salary') or 0),
                        approved_limit=float(row.get('approved_limit') or calculate_approved_limit(float(row.get('monthly_salary') or 0))),
                        current_debt=float(row.get('current_debt') or 0)
                    )
        except Exception as e:
            print('Error ingesting customers:', e)
    if os.path.exists(loan_file):
        try:
            df = pd.read_excel(loan_file)
            for _, row in df.iterrows():
                # expected columns: customer id, loan id, loan amount, tenure, interest rate, monthly repayment (emi), EMIs paid on time, start date, end date
                cid = row.get('customer id') or row.get('customer_id') or None
                if pd.isna(cid):
                    continue
                try:
                    customer = Customer.objects.get(customer_id=int(cid))
                except Customer.DoesNotExist:
                    continue
                loan_id = row.get('loan id') or None
                start_date = None
                end_date = None
                try:
                    if not pd.isna(row.get('start date')):
                        start_date = pd.to_datetime(row.get('start date')).date()
                except:
                    pass
                try:
                    if not pd.isna(row.get('end date')):
                        end_date = pd.to_datetime(row.get('end date')).date()
                except:
                    pass
                if loan_id and not pd.isna(loan_id):
                    Loan.objects.update_or_create(loan_id=int(loan_id), defaults={
                        'customer': customer,
                        'loan_amount': float(row.get('loan amount') or 0),
                        'tenure': int(row.get('tenure') or 0),
                        'interest_rate': float(row.get('interest rate') or 0),
                        'emis_paid_on_time': int(row.get('EMIs paid on time') or 0),
                        'start_date': start_date,
                        'end_date': end_date,
                        'active': True
                    })
                else:
                    Loan.objects.create(
                        customer=customer,
                        loan_amount=float(row.get('loan amount') or 0),
                        tenure=int(row.get('tenure') or 0),
                        interest_rate=float(row.get('interest rate') or 0),
                        emis_paid_on_time=int(row.get('EMIs paid on time') or 0),
                        start_date=start_date,
                        end_date=end_date,
                        active=True
                    )
        except Exception as e:
            print('Error ingesting loans:', e)
