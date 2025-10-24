from django.shortcuts import render

from rest_framework import viewsets, permissions
from .models import Expense, Category
from .serializers import ExpenseSerializer, CategorySerializer

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated]

class ExpenseViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Expense.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

from datetime import date
from calendar import monthrange
from django.db.models import Sum
from rest_framework.decorators import action
from rest_framework.response import Response

class ExpenseViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Expense.objects.filter(user=self.request.user).select_related('category')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['get'], url_path='summary')
    def summary(self, request):
        month_str = request.query_params.get('month')
        if month_str:
            year, mon = [int(x) for x in month_str.split('-')[:2]]
        else:
            today = date.today()
            year, mon = today.year, today.month

        start = date(year, mon, 1)
        end = date(year, mon, monthrange(year, mon)[1])

        qs = self.get_queryset().filter(date__range=[start, end])

        total = qs.aggregate(total=Sum('amount'))['total'] or 0
        per_cat = (
            qs.values('category__id', 'category__name')
              .annotate(sum=Sum('amount'))
              .order_by('category__name')
        )

        return Response({
            "month": f"{year:04d}-{mon:02d}",
            "total_spent": total,
            "by_category": [
                {"id": r["category__id"], "name": r["category__name"], "sum": r["sum"]}
                for r in per_cat
            ]
        })
