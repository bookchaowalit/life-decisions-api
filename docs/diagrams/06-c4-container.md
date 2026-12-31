# 06 — C4 Container

ทะเบียนการตัดสินใจ ประวัติ และรอบทบทวน มีฐานข้อมูลของตัวเอง ใช้โค้ดของ repo นี้เอง (`src/solo_decisions/`) ไม่ได้ใช้แพ็กเกจ `platform-cellkit` ขั้นตอนธุรกิจอยู่ใน [01](01-business-process.md)

อ่านจาก commit `d29b5b0267` เมื่อ 2026-12-31

```mermaid
flowchart TB
  CALLER["ผู้เรียก: เว็บ, MCP, งานอัตโนมัติ (ถือ token ของตัวเอง)"]
  subgraph RW["Railway project life-decisions-api (Docker image เดียว)"]
    API["decisions-api: FastAPI, /health, หลับเมื่อไม่มีคนใช้"]
    PUB["decisions-publisher: cron 5 * * * * UTC"]
  end
  MCP["decisions-mcp: stdio ในเครื่องของเจ้าของ"]
  DBT["decisions-db: migrate, provision ในเครื่องของเจ้าของ"]
  DB[("Neon Postgres schema decisions, RLS ต่อ workspace")]
  EP["empire-platform: สิทธิ์ การบันทึกการทำงาน audit, graph"]
  CALLER -->|HTTPS, Bearer JWT| API
  MCP -->|HTTPS, token ของผู้เรียก| API
  API -->|role decisions_api| DB
  API -->|ถามสิทธิ์และบันทึกการเขียน| EP
  API -->|graph events ทันทีหลังเขียน เมื่อมี publisher token| EP
  PUB -->|role decisions_publisher| DB
  PUB -->|graph events ที่ค้าง| EP
  DBT -->|role decisions_migrator| DB
```

## ส่วนประกอบ

| ส่วน | รันที่ไหน | ทำอะไร |
|---|---|---|
| `decisions-api` | Railway | API ตรวจ JWT เอง แล้วถามสิทธิ์ที่ empire-platform |
| `decisions-publisher` | Railway cron ทุกชั่วโมง นาทีที่ 5 | ส่ง event ใน outbox ที่ค้าง เฉพาะ workspace ของ publisher token แถวที่เพิ่งพลาดต้องรอไม่เกิน 600 วินาทีก่อนลองได้อีก |
| `decisions-mcp` | เครื่องที่เปิด MCP | เรียก API ด้วย token ของผู้เรียก ไม่แตะฐานข้อมูล |
| `decisions-db` | เครื่องของเจ้าของ | สร้างฐานข้อมูลและรัน migration ไม่ได้รันเองตอนปล่อย |

## ข้อมูล

- `decisions.records` การตัดสินใจ
- `decisions.events` ประวัติของแต่ละเรื่อง
- `decisions.reviews` รอบทบทวน
- `decisions.create_keys` กันสร้างซ้ำ
- `decisions.outbox` event ที่รอส่ง

## เมื่อบางส่วนล่ม

| ล่ม | ผล |
|---|---|
| empire-platform | อ่านและเขียนไม่ได้ (503) ตั้งใจให้เป็นแบบนี้ เพราะไม่รู้สิทธิ์ก็ไม่ให้ผ่าน |
| ฐานข้อมูล Neon | อ่านและเขียนไม่ได้ แต่ `/health` ยังตอบปกติ เพราะบอกแค่ว่าโปรแกรมเปิดอยู่ |
| ปลายทาง graph | การเขียนสำเร็จตามปกติ event ค้างใน outbox แล้วส่งใหม่ตามรอบ cron ทุกชั่วโมง หรือหลังการเขียนครั้งถัดไป เฉพาะ workspace ของ publisher token |

## ปล่อยและย้อนกลับ

รวมเข้า `main` แล้ว Railway ปล่อยเองหลัง CI ผ่าน ย้อนกลับด้วยการ redeploy รุ่นก่อนใน Railway migration เพิ่มไฟล์ใหม่ต่อท้ายเท่านั้น

Sources: `.railway/railway.ts`, `pyproject.toml`, `migrations/`, `src/solo_decisions/app.py`, `platform.py`, `publisher.py`, `db.py`, `mcp_server.py`
