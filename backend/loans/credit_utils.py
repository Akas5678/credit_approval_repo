from .models import Customer, Loan
from django.db.models import Sum, Q
from datetime import date

def round_to_nearest_lakh(value):
    # round to nearest lakh (100000)
    return round(value / 100000) * 100000

def calculate_approved_limit(monthly_salary):
    return round_to_nearest_lakh(36 * monthly_salary)

def calculate_credit_score(customer: Customer):
    # Simple heuristic combining components:
    loans = Loan.objects.filter(customer=customer)
    total_current_loans = loans.filter(active=True).aggregate(total=Sum('loan_amount'))['total'] or 0
    if total_current_loans > customer.approved_limit:
        return 0
    # i) Past loans paid on time ratio (emis_paid_on_time / total loans)
    past = loans.exclude(start_date=None)
    total_loans = past.count() or 1
    on_time_sum = past.aggregate(total=Sum('emis_paid_on_time'))['total'] or 0
    ratio_on_time = min(1.0, on_time_sum / (total_loans * 12))  # rough metric
    # ii) number of loans taken - fewer is better
    num_loans = total_loans
    loans_score = max(0, 1 - (num_loans - 1)*0.1)
    # iii) loan activity current year
    current_year = date.today().year
    activity = loans.filter(start_date__year=current_year).count()
    activity_score = 1 if activity==0 else max(0, 1 - activity*0.1)
    # iv) loan approved volume: smaller relative to limit is better
    vol_ratio = (total_current_loans / (customer.approved_limit or 1))
    vol_score = max(0, 1 - vol_ratio)
    # combine
    score = (ratio_on_time*40 + loans_score*20 + activity_score*20 + vol_score*20)
    return int(score)
