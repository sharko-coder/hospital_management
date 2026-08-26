"""
pdf_utils.py — generates a simple, clean prescription PDF for patients
to download. Uses fpdf2 (lightweight, no system dependencies).
"""

from fpdf import FPDF


def generate_prescription_pdf(patient_name, doctor_name, department_name,
                               appointment_date, medicines, notes) -> bytes:
    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(15, 110, 106)
    pdf.cell(0, 12, "MedConnect", ln=True)

    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(90, 90, 90)
    pdf.cell(0, 8, "Prescription", ln=True)
    pdf.ln(4)

    pdf.set_draw_color(220, 232, 230)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(6)

    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(40, 8, "Patient:")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, patient_name, ln=True)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(40, 8, "Doctor:")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Dr. {doctor_name} ({department_name})", ln=True)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(40, 8, "Date:")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, str(appointment_date), ln=True)
    pdf.ln(6)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Medicines / Instructions", ln=True)
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 7, medicines or "-")
    pdf.ln(2)

    if notes:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Notes", ln=True)
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(0, 7, notes)

    pdf.ln(10)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(140, 140, 140)
    pdf.multi_cell(0, 6, "This is a system-generated prescription from MedConnect. "
                         "For questions, contact your doctor directly.")

    return bytes(pdf.output())
