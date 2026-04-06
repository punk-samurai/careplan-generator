import uuid
from django.db import models


class Patient(models.Model):
    """
    Patient table — stores demographics.
    One patient can have many orders (one-to-many relationship).
    MRN is the unique business identifier (6-digit Medical Record Number).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    mrn = models.CharField(max_length=6, unique=True)    # 6-digit, unique per patient
    date_of_birth = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'patients'

    def __str__(self):
        return f"{self.first_name} {self.last_name} (MRN: {self.mrn})"


class Provider(models.Model):
    """
    Provider table — stores referring provider info.
    NPI (National Provider Identifier) is a 10-digit unique national ID.
    One provider can appear on many orders.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    npi = models.CharField(max_length=10, unique=True)   # 10-digit, nationally unique

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'providers'

    def __str__(self):
        return f"{self.name} (NPI: {self.npi})"


class Order(models.Model):
    """
    Order table — one row = one medication order for one patient.
    Foreign keys point to Patient and Provider.
    Each order produces exactly one CarePlan.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Foreign keys: the "pointers" to other tables.
    # If patient has 5 orders, patient info is stored once — orders just reference it.
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='orders')
    provider = models.ForeignKey(Provider, on_delete=models.CASCADE, related_name='orders')

    # Per-order fields (these can differ across orders for the same patient)
    medication_name = models.CharField(max_length=200)
    primary_diagnosis = models.CharField(max_length=10)          # ICD-10 code, e.g. "G70.0"
    additional_diagnoses = models.JSONField(default=list, blank=True)  # list of ICD-10 codes
    medication_history = models.JSONField(default=list, blank=True)    # list of med strings
    patient_records = models.TextField(blank=True, default='')

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'orders'
        ordering = ['-created_at']   # newest first

    def __str__(self):
        return f"Order {self.id} — {self.patient} — {self.medication_name}"


class CarePlan(models.Model):
    """
    CarePlan table — one care plan per order (one-to-one).
    Tracks the LLM generation lifecycle: pending → processing → completed / failed.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # OneToOneField = each order has exactly one care plan, no more
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name='care_plan')

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    content = models.TextField(blank=True, default='')         # the generated care plan text
    error_message = models.TextField(blank=True, default='')   # error info if LLM call failed

    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'care_plans'

    def __str__(self):
        return f"CarePlan for Order {self.order_id} — {self.status}"