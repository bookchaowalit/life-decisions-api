# ADR-0001 — ทะเบียนการตัดสินใจแยกเป็นบริการเดี่ยว ใช้สิทธิ์และ audit จาก empire-platform

- Status: accepted (บันทึกย้อนหลัง 2026-12-31 จากโค้ดที่ใช้อยู่)
- Date of decision: 2026-10-10 (commit แรก `6e68668`)

## Context

การตัดสินใจต้องมีประวัติที่แก้ย้อนหลังไม่ได้ง่าย และการอนุมัติต้องใช้สิทธิ์ต่างจากการแก้ข้อความ

## Decision

- แถวการตัดสินใจ ประวัติ และ outbox เขียนใน transaction เดียวกัน
- สิทธิ์ `approve` แยกจาก `write` และการแก้เนื้อหาที่อนุมัติแล้วทำให้กลับเป็นรออนุมัติ
- ส่ง token ของผู้เรียกไปถาม empire-platform ทุกครั้ง ถามไม่ได้ถือว่าไม่อนุญาต
- ชื่อเรื่องที่เป็นข้อมูลอ่อนไหวไม่ถูกส่งไป graph

## Consequences

- empire-platform ล่มแล้วบริการนี้ใช้ไม่ได้ แม้ฐานข้อมูลของตัวเองยังดี
- โค้ดพื้นฐานเป็นของ repo นี้เอง การแก้ใน `platform-cellkit` จึงไม่มาถึงเองที่นี่

## Alternatives considered

[ต้องยืนยัน] ไม่พบบันทึกทางเลือกอื่นใน repo นี้

## Evidence

`.railway/railway.ts`, `pyproject.toml`, `migrations/`, `src/solo_decisions/app.py`, `platform.py`, `publisher.py`, `db.py`, `mcp_server.py`
