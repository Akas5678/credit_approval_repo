from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Customer, Loan
from .serializers import RegisterSerializer, CustomerSerializer, LoanSerializer
from .credit_utils import calculate_approved_limit, calculate_credit_score
from django.shortcuts import get_object_or_404
from math import isclose

class RegisterView(APIView):
    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data
        approved_limit = calculate_approved_limit(data['monthly_income'])
        cust = Customer.objects.create(
            first_name=data['first_name'],
            last_name=data['last_name'],
            age=data['age'],
            monthly_salary=data['monthly_income'],
            approved_limit=approved_limit,
            phone_number=data['phone_number']
        )
        out = {
            'customer_id': cust.customer_id,
            'name': f"{cust.first_name} {cust.last_name}",
            'age': cust.age,
            'monthly_income': cust.monthly_salary,
            'approved_limit': cust.approved_limit,
            'phone_number': cust.phone_number
        }
        return Response(out, status=status.HTTP_201_CREATED)

class CheckEligibilityView(APIView):
    def post(self, request):
        data = request.data
        try:
            cid = int(data.get('customer_id'))
        except:
            return Response({'detail':'Invalid customer_id'}, status=status.HTTP_400_BAD_REQUEST)
        customer = get_object_or_404(Customer, customer_id=cid)
        loan_amount = float(data.get('loan_amount',0))
        interest_rate = float(data.get('interest_rate',0))
        tenure = int(data.get('tenure',0))
        score = calculate_credit_score(customer)
        # If sum of all current EMIs > 50% of monthly salary , don’t approve any loans
        current_emis_sum = sum([l.monthly_repayment or 0 for l in customer.loans.filter(active=True)])
        if current_emis_sum > 0.5 * customer.monthly_salary:
            return Response({
                'customer_id': customer.customer_id,
                'approval': False,
                'interest_rate': interest_rate,
                'corrected_interest_rate': interest_rate,
                'tenure': tenure,
                'monthly_installment': None
            })
        corrected_rate = interest_rate
        approval = False
        # determine slab
        if score > 50:
            approval = True
            min_rate = 0.0
        elif 30 < score <= 50:
            min_rate = 12.0
            approval = interest_rate > 12.0
        elif 10 < score <= 30:
            min_rate = 16.0
            approval = interest_rate > 16.0
        else:
            min_rate = None
            approval = False
        if customer.current_debt + loan_amount > customer.approved_limit:
            approval = False
            score = 0
        if min_rate is not None and interest_rate < min_rate:
            corrected_rate = min_rate
        # monthly installment (EMI) using compound interest formula
        r = (corrected_rate/100)/12 if corrected_rate is not None else 0
        P = loan_amount
        n = tenure
        if r == 0:
            emi = P / n if n else None
        else:
            emi = P * r * (1+r)**n / ((1+r)**n - 1) if n else None
        emi = round(emi,2) if emi else None
        return Response({
            'customer_id': customer.customer_id,
            'approval': approval,
            'interest_rate': interest_rate,
            'corrected_interest_rate': corrected_rate,
            'tenure': tenure,
            'monthly_installment': emi
        })

class CreateLoanView(APIView):
    def post(self, request):
        data = request.data
        cid = data.get('customer_id')
        if cid is None:
            return Response({'detail':'customer_id required'}, status=status.HTTP_400_BAD_REQUEST)
        customer = get_object_or_404(Customer, customer_id=cid)
        # reuse check eligibility logic
        from .views import CheckEligibilityView
        eligibility_resp = CheckEligibilityView().post(request)
        result = eligibility_resp.data
        if not result.get('approval'):
            return Response({'loan_id': None, 'customer_id': customer.customer_id, 'loan_approved': False, 'message':'Not approved', 'monthly_installment': result.get('monthly_installment')}, status=status.HTTP_200_OK)
        # create loan with corrected interest if any
        corrected_rate = result.get('corrected_interest_rate') or data.get('interest_rate')
        loan = Loan.objects.create(
            customer=customer,
            loan_amount=float(data.get('loan_amount')),
            tenure=int(data.get('tenure')),
            interest_rate=float(corrected_rate)
        )
        # update customer's current_debt
        customer.current_debt = (customer.current_debt or 0) + loan.loan_amount
        customer.save()
        return Response({'loan_id': loan.loan_id, 'customer_id': customer.customer_id, 'loan_approved': True, 'message':'Loan approved', 'monthly_installment': loan.monthly_repayment})

class ViewLoanView(APIView):
    def get(self, request, loan_id):
        loan = get_object_or_404(Loan, loan_id=loan_id)
        cust = loan.customer
        return Response({
            'loan_id': loan.loan_id,
            'customer': {
                'id': cust.customer_id,
                'first_name': cust.first_name,
                'last_name': cust.last_name,
                'phone_number': cust.phone_number,
                'age': cust.age
            },
            'loan_amount': loan.loan_amount,
            'interest_rate': loan.interest_rate,
            'monthly_installment': loan.monthly_repayment,
            'tenure': loan.tenure
        })

class ViewLoansByCustomer(APIView):
    def get(self, request, customer_id):
        customer = get_object_or_404(Customer, customer_id=customer_id)
        loans = customer.loans.filter(active=True)
        out = []
        for l in loans:
            # estimate repayments left
            # very rough: if start_date/end_date present compute remaining months else tenure
            remaining = l.tenure
            out.append({
                'loan_id': l.loan_id,
                'loan_amount': l.loan_amount,
                'interest_rate': l.interest_rate,
                'monthly_installment': l.monthly_repayment,
                'repayments_left': remaining
            })
        return Response(out)
