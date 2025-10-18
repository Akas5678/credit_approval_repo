from django.db import models
from django.utils import timezone

class Customer(models.Model):
    customer_id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=30)
    age = models.IntegerField(null=True, blank=True)
    monthly_salary = models.FloatField(default=0)
    approved_limit = models.FloatField(default=0)
    current_debt = models.FloatField(default=0)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.customer_id})"

class Loan(models.Model):
    loan_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customer, related_name='loans', on_delete=models.CASCADE)
    loan_amount = models.FloatField()
    tenure = models.IntegerField(help_text='Tenure in months')
    interest_rate = models.FloatField(help_text='Annual interest rate in percentage')
    monthly_repayment = models.FloatField(null=True, blank=True)
    emis_paid_on_time = models.IntegerField(default=0)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        # calculate monthly repayment using compound interest formula (EMI)
        # EMI = P * r * (1+r)^n / ((1+r)^n - 1) where r = monthly rate (decimal)
        if self.interest_rate is not None and self.tenure:
            r = (self.interest_rate/100)/12
            P = self.loan_amount
            n = self.tenure
            if r == 0:
                emi = P / n
            else:
                emi = P * r * (1+r)**n / ((1+r)**n - 1)
            self.monthly_repayment = round(emi, 2)
        super().save(*args, **kwargs)
