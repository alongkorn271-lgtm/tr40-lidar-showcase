# TR40 LiDAR — ข้อมูลดาวน์โหลด / Downloads

สถานี: NARIT เชียงใหม่ (18.8542 N, 98.9586 E) · เครื่อง: TR40 elastic Mie lidar 532 nm
ช่วงข้อมูล / Period: 2026-11-18 – 2026-11-24 · สร้างไฟล์ / Written: 2026-12-03

แต่ละวันมี 2 ไฟล์ / Two files per day:
- `TR40-<วัน>-summary.csv` — หนึ่งแถวต่อหนึ่งโปรไฟล์ / one row per profile
- `TR40-<วัน>-profiles.nc` — NetCDF ความสูง × เวลา / height × time

## เวลา / Time
เวลาในไฟล์ CSV `time_local` เป็นเวลาท้องถิ่น (UTC+7) และ `time_utc` เป็น UTC ส่วน `time` ใน NetCDF เป็น UTC
ทุกเวลาเป็น **เวลาจบการเก็บ** ของไฟล์ Licel / Every time is the **end** of the Licel acquisition.

## CSV
| คอลัมน์ / Column | ความหมาย / Meaning |
|---|---|
| `time_local` | เวลาท้องถิ่น UTC+7 |
| `time_utc` | เวลา UTC |
| `day_period` | night / morning / afternoon (ว่าง = ไม่ทราบ) |
| `shots` | จำนวน laser shot ของโปรไฟล์ |
| `alt_m` | ยอดละอองบนสุด ALT (m เหนือเครื่อง): ขอบที่สูงที่สุดบน NRB ∥ ที่แรง ≥ 70 % ของขอบที่แรงที่สุด (Haar ปรับขนาดตามความสูง) ตัดสินจาก TR40 อย่างเดียว / topmost aerosol top, decided from the TR40 alone |
| `rawqc_nrb` | ผล Raw QC สำหรับ NRB: USABLE / LIMITED (ใช้ได้แต่มีข้อจำกัด) / UNUSABLE |
| `rawqc_delta` | ผล Raw QC สำหรับ δ: USABLE / LIMITED / UNUSABLE |
| `rawqc_nrb_reason` | เหตุผลของ Raw QC สำหรับ NRB (ว่าง = USABLE) / why NRB is LIMITED or UNUSABLE |
| `rawqc_delta_reason` | เหตุผลของ Raw QC สำหรับ δ / why δ is LIMITED or UNUSABLE |

ช่องว่าง = ไม่มีค่า / An empty cell means no value.

## NetCDF
มิติ / Dimensions: `time`, `height` (ศูนย์กลาง bin 15 m จาก 150 ถึง 15000 m)

| ตัวแปร / Variable | หน่วย / Units | ความหมาย / Meaning |
|---|---|---|
| `nrb_co` | 1 | NRB ช่อง ∥ แต่ละโปรไฟล์หารด้วยค่าสูงสุดใต้ 6 km ของโปรไฟล์นั้นเอง (per profile: ดูรูปร่างโปรไฟล์ ไม่ใช่เทียบปริมาณข้ามเวลา; เมฆอาจเกิน 1) |
| `nrb_cross` | 1 | NRB ช่อง ⊥ หารด้วยค่าสูงสุดใต้ 6 km ของโปรไฟล์นั้นเอง (per profile) |
| `delta_v` | 1 | volume linear depolarization ratio (คาลิเบรตแล้ว) |
| `aerosol_class` | — | ชนิดอนุภาค (ตารางล่าง), −1 = ไม่มีค่า |
| `qc_flag` | — | ธงคุณภาพแบบ bitmask (ตารางล่าง) |

ชนิดอนุภาค (two-axis typing: particle depolarization × attenuated scattering ratio):

| code | class |
|---|---|
| 0 | clean air |
| 1 | dense spherical (smoke / heavy haze) |
| 2 | light spherical (haze) |
| 3 | mixed (smoke/haze + dust) |
| 4 | dust |
| 5 | cloud |
| 6 | no type |

`qc_flag` bitmask:

| bit | ความหมาย / Meaning |
|---|---|
| 1 | กลางวัน (สัญญาณ TR40 อ่อนจากแสงอาทิตย์) / daytime |
| 2 | ชนิดอนุภาค = cloud / cloud class |
| 4 | SNR ∥ < 3 หรือไม่มี NRB / low SNR or no NRB |
| 8 | Raw QC ของ NRB = UNUSABLE / Raw QC unusable |
| 16 | Raw QC ของ NRB = LIMITED ใช้ได้แต่มีข้อจำกัด (เหตุผลใน CSV) / usable with a caveat, see the CSV reason |

## วิธีคำนวณโดยย่อ / Method
NRB: raw analog + photon → dead-time correction → glue → − background → − afterpulse → ÷ overlap
→ × R² → ÷ energy → ÷ its own maximum (per profile). δ: ⊥/∥ calibrated. ALT: the highest Haar wavelet
edge on the ∥ NRB that is at least 70 % as strong as the strongest edge (window grows with height),
decided from the TR40 alone. Particle type: calibrated particle depolarization × attenuated scattering
ratio. ข้อมูลย่อจากความละเอียด 3.75 m เป็น 15 m (ค่าเฉลี่ย; ชนิดอนุภาคใช้ค่าที่ศูนย์กลาง bin)

## สัญญาอนุญาตและการอ้างอิง / License and citation
CC BY 4.0

อ้างอิง / Cite as: NARIT TR40 LiDAR team, TR40 532 nm elastic lidar, Chiang Mai, 2026-11-18 – 2026-11-24.
National Astronomical Research Institute of Thailand (NARIT).
