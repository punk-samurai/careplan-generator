import uuid
import threading
from django.http import JsonResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import json
import anthropic
import os

# ============================================================
# 内存存储：用字典代替数据库
# key = order_id (str), value = order dict
# ============================================================
orders_store = {}

def call_llm(order_id: str, patient_info: dict):
    """
    同步调用 Claude API 生成 care plan。
    生成完成后直接更新内存里的 order。
    """
    # 先把状态改成 processing
    orders_store[order_id]["status"] = "processing"

    try:
        client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

        # 把病人信息拼成 prompt
        prompt = f"""
You are a clinical pharmacist. Generate a professional care plan for the following patient.

Patient Information:
- Name: {patient_info.get('first_name')} {patient_info.get('last_name')}
- MRN: {patient_info.get('mrn')}
- Primary Diagnosis: {patient_info.get('primary_diagnosis')}
- Medication: {patient_info.get('medication_name')}
- Additional Diagnoses: {patient_info.get('additional_diagnoses', [])}
- Medication History: {patient_info.get('medication_history', [])}
- Patient Records: {patient_info.get('patient_records', '')}
- Referring Provider: {patient_info.get('referring_provider')}

Generate a care plan with these exact sections:
1. Problem List / Drug Therapy Problems (DTPs)
2. Goals (SMART goals)
3. Pharmacist Interventions / Plan
4. Monitoring Plan & Lab Schedule

Be specific and clinically detailed.
"""

        message = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}]
        )

        # 成功：更新状态和内容
        orders_store[order_id]["status"] = "completed"
        orders_store[order_id]["care_plan_content"] = message.content[0].text

    except Exception as e:
        # 失败：记录错误，状态改成 failed
        orders_store[order_id]["status"] = "failed"
        orders_store[order_id]["error"] = "Care plan generation failed"
        print(f"LLM call failed for order {order_id}: {e}")


@method_decorator(csrf_exempt, name='dispatch')
class OrderView(View):
    """
    POST /api/orders/   → 创建订单，同步调用 LLM，等待完成
    """

    def post(self, request):
        try:
            body = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)

        # 生成唯一 ID
        order_id = str(uuid.uuid4())

        # 把订单存到内存，初始状态是 pending
        orders_store[order_id] = {
            "id": order_id,
            "status": "pending",
            "patient_info": body,
            "care_plan_content": None,
            "error": None,
        }

        # 同步调用 LLM（用户在这里等 10-20 秒）
        call_llm(order_id, body)

        # LLM 跑完了，返回结果给前端
        order = orders_store[order_id]
        return JsonResponse({
            "id": order_id,
            "status": order["status"],
            "care_plan_content": order["care_plan_content"],
            "error": order["error"],
        })


@method_decorator(csrf_exempt, name='dispatch')
class OrderDetailView(View):
    """
    GET /api/orders/{id}/ → 查询某个订单的状态和 care plan
    """

    def get(self, request, order_id):
        order = orders_store.get(order_id)

        if not order:
            return JsonResponse({"error": "Order not found"}, status=404)

        return JsonResponse({
            "id": order["id"],
            "status": order["status"],
            # 只有 completed 才返回 care plan 内容
            "care_plan_content": order["care_plan_content"] if order["status"] == "completed" else None,
            "error": order["error"],
        })
