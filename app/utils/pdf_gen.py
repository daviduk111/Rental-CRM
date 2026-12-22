from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from io import BytesIO

def generate_rental_pdf(order, client, tool): # <--- ПЕРЕВІР ЦЮ НАЗВУ
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)

    # Заголовок
    p.setFont("Helvetica-Bold", 16)
    p.drawString(100, 800, f"Rental Agreement #{order.id}")

    # Дані
    p.setFont("Helvetica", 12)
    p.drawString(100, 750, f"Client: {client.full_name}")
    p.drawString(100, 730, f"Phone: {client.phone}")
    p.drawString(100, 710, f"Tool: {tool.name}")

    p.drawString(100, 650, f"Total Cost: {order.total_cost} UAH")

    p.showPage()
    p.save()

    buffer.seek(0)
    return buffer