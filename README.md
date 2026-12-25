# 🕊️ Chaparino

**Chaparino** is a lightweight, modular messaging microservice designed to bridge the gap between your application and various communication gateways. It currently provides out-of-the-box support for **[SMS.ir](http://SMS.ir)**, **[Faraz SMS](https://farazsms.com)**, and the **[Bale](https://ble.ir)** messaging platform.

Built with **FastAPI**, Chaparino focuses on high-performance dispatch, dynamic templating, and seamless bulk messaging orchestration.

**[CHAPARINO.IR](https://chaparino.ir/)**

---

## ✨ Key Features

* **Multi-Provider Support**: Unified interface for [SMS.ir](http://SMS.ir) and [Faraz SMS](https://farazsms.com) (SMS gateways) and [Bale](https://ble.ir) (Messaging API).
* **API Key Authentication**: Secure endpoint access with a custom `X-API-Key` header and multi-client environment mapping.
* **Dynamic Templating**: Centralized template management using Python-based string formatting for variables like `{name}`, `{code}`, or `{time}`.
* **Intelligent Phone Normalization**: Automatically formats phone numbers for different providers (e.g., converting `0912...` to international `98912...` for Bale).
* **Bulk Dispatch**: High-efficiency batch processing for **CSV** and **Excel** files.
* **Developer Friendly**: Auto-generated interactive API documentation via Swagger UI.
* **Docker Ready**: Streamlined deployment using containerization.


---

## 🛠 Project Structure

```text
.
├── app
│   ├── main.py          # FastAPI entry point, API routing & Authentication middleware
│   ├── core.py          # Core logic, provider integration & normalization
│   ├── templates.py     # Message template definitions & logic
│   └── utils.py         # File processing utilities (CSV/Excel)
├── tests
│   └── test_farazsms.py # Faraz SMS provider and routing tests
├── data                 # Optional directory for bulk data files
├── .env                 # Environment variables (excluded from Git)
└── Dockerfile           # Docker image configuration

```

---

## 🚀 Getting Started

### 1. Environment Configuration

Create a `.env` file in the root directory and populate it with your credentials:

```env
BALE_ACCESS_KEY=your_access_key
BALE_BOT_ID=your_bot_id
SMS_IR_KEY=your_api_key
SMS_IR_LINE=your_line_number
FARAZSMS_KEY=your_api_key
FARAZSMS_LINE=your_line_number
FARAZSMS_PATTERN_CODE=your_pattern_code

# Allowed clients in JSON format (Do NOT wrap the value in outer single/double quotes)
CHAPARINO_CLIENTS={"client-name": "secure_api_key_here", "another-client": "another_secure_key"}

```

### 2. Run with Docker (Recommended)

```bash
docker build -t chaparino .
docker run -p 8000:8000 --env-file .env chaparino

```

### 3. Local Installation

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload

```

---

## 📖 API Documentation

Once the service is running, access the interactive docs at `http://localhost:8000/docs`.

> 🔒 **Authentication**: All endpoints require the `X-API-Key` header populated with a valid key defined in your `CHAPARINO_CLIENTS` environment variable.

### Single Dispatch

**Endpoint:** `POST /send/single`

| Header / Parameter | Type | Description |
| --- | --- | --- |
| `X-API-Key` **(Header)** | string | Your secure API client key |
| `provider` | string | `sms`, `farazsms`, or `bale` |
| `template` | string | Template name (e.g., `otp`, `welcome`) |
| `phone` | string | Recipient phone number |
| `params` | JSON string | Template variables: `{"name": "Hesam"}` |

### Bulk Dispatch

**Endpoint:** `POST /send/bulk` Upload a CSV or Excel file. The system expects a `phone` column; all other columns are automatically mapped to template variables. Requires `X-API-Key` header.

---

## 📝 Managing Templates

Templates are managed in `app/templates.py`. You can combine static strings with dynamic placeholders:

```python
# Example Template Definition
"welcome": "Hello {name}, welcome to {company_name}!"

```

### Usage Examples (cURL)

**Single Send:**

```bash
curl -X 'POST' \
  'http://localhost:8000/send/single' \
  -H 'X-API-Key: secure_api_key_here' \
  -H 'Content-Type: multipart/form-data' \
  -F 'provider=bale' \
  -F 'template=otp' \
  -F 'phone=0912XXXXXXX' \
  -F 'params={"code": "2829", "company_name": "Chaparino"}'

```

**Faraz SMS single send:**

```bash
curl -X 'POST' \
  'http://localhost:8000/send/single' \
  -H 'X-API-Key: secure_api_key_here' \
  -H 'Content-Type: multipart/form-data' \
  -F 'provider=farazsms' \
  -F 'template=otp' \
  -F 'phone=0912XXXXXXX' \
  -F 'params={"code": "2829"}'
```

When `provider=farazsms` and `template=otp`, Chaparino uses the Faraz SMS pattern endpoint if `FARAZSMS_PATTERN_CODE` is set. Other templates are sent as simple SMS with the rendered text.

**Bulk Send via CSV:**

```bash
curl -X 'POST' \
  'http://localhost:8000/send/bulk' \
  -H 'X-API-Key: secure_api_key_here' \
  -H 'Content-Type: multipart/form-data' \
  -F 'provider=sms' \
  -F 'template=announcement' \
  -F 'file=@/path/to/users.csv'

```

---

## 📡 Faraz SMS Provider

Faraz SMS is available as provider `farazsms`. Official REST docs: [docs.farazsms.com](https://docs.farazsms.com). Website: [farazsms.com](https://farazsms.com).

| Setting | Value |
| --- | --- |
| Base URL | `https://api.farazsms.com` |
| Auth header | `Api-Key: <YOUR_API_KEY>` |
| Simple SMS | `POST /ws/v1/sms/simple` |
| Pattern / OTP SMS | `POST /ws/v1/sms/pattern` |

Simple SMS JSON body:

```json
{"text": "<message>", "recipients": ["09120000000"], "line_number": "<line_number>", "number_format": "english"}
```

Pattern / OTP JSON body:

```json
{"code": "<pattern_code>", "attributes": {"var1": "1"}, "recipient": "09120000000", "line_number": "<line_number>", "number_format": "english"}
```

Configure `FARAZSMS_KEY`, `FARAZSMS_LINE`, and optionally `FARAZSMS_PATTERN_CODE` in `.env`. Phone numbers are normalized to the local `09...` format before dispatch.

---

## 📂 Bulk File Samples

The system intelligently restores missing leading zeros often removed by Excel formatting.

**Sample 1 (Announcement):**

| phone | name | time |
| --- | --- | --- |
| 09121111111 | Ali Alavi | 10:30 |

**Sample 2 (OTP - Missing Zeros):**

| phone | code |
| --- | --- |
| 912XXXXXXX | 8713 |

---

## 🤝 Contributing

Contributions are welcome! If you'd like to add support for new providers (Telegram, WhatsApp, etc.), please submit a Pull Request or open an issue.

---

## 📄 License

**MIT No Attribution**

Copyright 2026 Amirhesamshahab ([hesamshahab.com](https://hesamshahab.com))

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so.
