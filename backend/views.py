import os
from django.http import JsonResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.utils import timezone
import json
import anthropic

from orders.models import Patient, Provider, Order, CarePlan


def call_llm(care_plan, patient, order):
    """
    Synchronous LLM call — still blocks the user (10-20 sec).
    We'll fix this in Day 4 with async + message queue.
    """
    # Update status in database
    care_plan.status = 'processing'
    care_plan.save()

    try:
        client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

        # Build prompt from database objects (not from raw dict anymore)
        prompt = f"""
You are a clinical pharmacist. Generate a professional care plan for the following patient.

Patient Information:
- Name: {patient.first_name} {patient.last_name}
- MRN: {patient.mrn}
- DOB: {patient.date_of_birth or 'Not provided'}
- Primary Diagnosis: {order.primary_diagnosis}
- Medication: {order.medication_name}
- Additional Diagnoses: {', '.join(order.additional_diagnoses) if order.additional_diagnoses else 'None'}
- Medication History: {', '.join(order.medication_history) if order.medication_history else 'None'}
- Patient Records: {order.patient_records or 'None provided'}
- Referring Provider: {order.provider.name} (NPI: {order.provider.npi})

Generate a care plan with these exact sections:
1. Problem List / Drug Therapy Problems (DTPs)
2. Goals (SMART goals)
3. Pharmacist Interventions / Plan
4. Monitoring Plan & Lab Schedule

Be specific and clinically detailed.
"""
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}]
        )

        # Success: save generated content to database
        care_plan.status = 'completed'
        care_plan.content = message.content[0].text
        care_plan.completed_at = timezone.now()
        care_plan.save()

    except Exception as e:
        # Failure: mark as failed so we know what happened
        care_plan.status = 'failed'
        care_plan.error_message = str(e)
        care_plan.save()
        print(f"LLM call failed for care_plan {care_plan.id}: {e}")


@method_decorator(csrf_exempt, name='dispatch')
class OrderView(View):
    """
    POST /api/orders/  →  Create patient/provider/order/careplan in DB,
                          then synchronously call LLM.
    """

    def post(self, request):
        try:
            body = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)

        # Step 1: Get or create Provider
        # Brief requirement: same NPI + different name = ERROR (not silent overwrite)
        npi = body.get('provider_npi', '')
        name = body.get('referring_provider', '')
        try:
            provider = Provider.objects.get(npi=npi)
            if provider.name != name:
                return JsonResponse(
                    {"error": f"Provider NPI {npi} is already registered under a different name: '{provider.name}'. "
                               f"If this is correct, use the registered name."},
                    status=400
                )
        except Provider.DoesNotExist:
            provider = Provider.objects.create(npi=npi, name=name)

        # Step 2: Get or create Patient
        # If MRN exists, reuse that patient row
        patient, _ = Patient.objects.get_or_create(
            mrn=body.get('mrn', ''),
            defaults={
                'first_name': body.get('first_name', ''),
                'last_name': body.get('last_name', ''),
                'date_of_birth': body.get('date_of_birth', None),
            }
        )

        # Step 3: Create Order row (always new — each submission = new order)
        order = Order.objects.create(
            patient=patient,
            provider=provider,
            medication_name=body.get('medication_name', ''),
            primary_diagnosis=body.get('primary_diagnosis', ''),
            additional_diagnoses=body.get('additional_diagnoses', []),
            medication_history=body.get('medication_history', []),
            patient_records=body.get('patient_records', ''),
        )

        # Step 4: Create CarePlan row (starts as pending)
        care_plan = CarePlan.objects.create(order=order)

        # Step 5: Synchronous LLM call — user waits here (Day 4 will fix this)
        call_llm(care_plan, patient, order)

        # Refresh to get latest status after LLM call
        care_plan.refresh_from_db()

        return JsonResponse({
            "id": str(order.id),
            "status": care_plan.status,
            "care_plan_content": care_plan.content if care_plan.status == 'completed' else None,
            "error": care_plan.error_message if care_plan.status == 'failed' else None,
        })


@method_decorator(csrf_exempt, name='dispatch')
class OrderDetailView(View):
    """
    GET /api/orders/{id}/  →  Look up order + care plan from database.
    """

    def get(self, request, order_id):
        try:
            # select_related: fetches order + care_plan + patient + provider in ONE query
            # instead of 4 separate queries (performance optimization)
            order = Order.objects.select_related(
                'care_plan', 'patient', 'provider'
            ).get(id=order_id)
        except Order.DoesNotExist:
            return JsonResponse({"error": "Order not found"}, status=404)

        care_plan = order.care_plan
        return JsonResponse({
            "id": str(order.id),
            "patient": f"{order.patient.first_name} {order.patient.last_name}",
            "medication": order.medication_name,
            "provider": order.provider.name,
            "status": care_plan.status,
            "care_plan_content": care_plan.content if care_plan.status == 'completed' else None,
            "error": care_plan.error_message if care_plan.status == 'failed' else None,
            "created_at": order.created_at.isoformat(),
            "completed_at": care_plan.completed_at.isoformat() if care_plan.completed_at else None,
        })
