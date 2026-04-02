# Care Plan Generator — MVP (Day 2)

## 怎么跑

### 1. 配置 API Key

把 `.env` 文件里的 `your-api-key-here` 替换成你的 Anthropic API key：

```
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxxxx
```

> 去这里拿 key：https://platform.claude.com/

### 2. 启动项目

```bash
docker-compose up --build
```

第一次 build 需要几分钟下载依赖，以后再启动就很快了。

### 3. 打开浏览器

- 前端：http://localhost:3000
- 后端 API：http://localhost:8000

### 4. 测试

填写表单，点击 "Generate Care Plan"，等待 10-30 秒，care plan 会显示出来。

---

## API 接口

### POST /api/orders/
提交病人信息，同步生成 care plan。

**Request body:**
```json
{
  "first_name": "Jane",
  "last_name": "Doe",
  "mrn": "123456",
  "referring_provider": "Dr. Smith",
  "referring_provider_npi": "1234567890",
  "primary_diagnosis": "G70.01",
  "medication_name": "IVIG",
  "additional_diagnoses": ["I10", "K21.0"],
  "medication_history": ["Pyridostigmine 60mg", "Prednisone 10mg"],
  "patient_records": "Patient presents with..."
}
```

**Response:**
```json
{
  "id": "uuid",
  "status": "completed",
  "care_plan_content": "Problem List...",
  "error": null
}
```

### GET /api/orders/{id}/
查询某个订单的状态和 care plan。

---

## 当前版本的限制（故意的！）

- ❌ 数据保存在内存里，重启就消失
- ❌ 没有输入验证
- ❌ 没有重复检测
- ❌ 同步调用 LLM，用户要等 10-30 秒

这些都是之后几天要解决的问题。

---

## 停止项目

```bash
docker-compose down
```
