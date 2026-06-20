from __future__ import annotations

import csv
import io
from typing import Optional

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .database import (
    create_order,
    dashboard_summary,
    delete_order,
    get_order,
    init_db,
    list_orders,
    update_status,
)
from .parser import parse_order_message


app = FastAPI(title="OrderLens PK")

templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Initialize database immediately so the app also works in tests and local reloads.
init_db()


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request) -> HTMLResponse:
    orders = list_orders()[:8]
    summary = dashboard_summary()

    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "summary": summary,
            "orders": orders,
        },
    )


@app.get("/new", response_class=HTMLResponse)
async def new_order(request: Request) -> HTMLResponse:
    sample = (
        "Name: Ayesha Khan\n"
        "Phone: 03001234567\n"
        "Address: House 24, Block B, Johar Town, Lahore\n"
        "City: Lahore\n"
        "Product: 2 pcs embroidered kurti\n"
        "COD: Rs 3450"
    )

    return templates.TemplateResponse(
        request,
        "new_order.html",
        {
            "sample": sample,
        },
    )


@app.post("/parse", response_class=HTMLResponse)
async def parse_order(request: Request, message: str = Form(...)) -> HTMLResponse:
    parsed = parse_order_message(message)

    return templates.TemplateResponse(
        request,
        "new_order.html",
        {
            "sample": message,
            "parsed": parsed,
        },
    )


@app.post("/orders/create")
async def save_order(
    customer_name: str = Form(...),
    phone: str = Form(""),
    city: str = Form(""),
    address: str = Form(""),
    items: str = Form(...),
    quantity: int = Form(1),
    cod_amount: int = Form(0),
    risk_score: int = Form(0),
    risk_label: str = Form("Low"),
    notes: str = Form(""),
) -> RedirectResponse:
    create_order(
        {
            "customer_name": customer_name,
            "phone": phone,
            "city": city,
            "address": address,
            "items": items,
            "quantity": quantity,
            "cod_amount": cod_amount,
            "risk_score": risk_score,
            "risk_label": risk_label,
            "notes": notes,
            "status": "Pending",
        }
    )

    return RedirectResponse(url="/orders", status_code=303)


@app.get("/orders", response_class=HTMLResponse)
async def orders_page(
    request: Request,
    status: Optional[str] = None,
    city: Optional[str] = None,
) -> HTMLResponse:
    orders = list_orders(status=status, city=city)

    return templates.TemplateResponse(
        request,
        "orders.html",
        {
            "orders": orders,
            "status_filter": status or "",
            "city_filter": city or "",
        },
    )


@app.post("/orders/{order_id}/status")
async def change_status(order_id: int, status: str = Form(...)) -> RedirectResponse:
    if status not in {"Pending", "Packed", "Shipped", "Delivered", "Cancelled"}:
        raise HTTPException(status_code=400, detail="Invalid order status")

    update_status(order_id, status)

    return RedirectResponse(url="/orders", status_code=303)


@app.post("/orders/{order_id}/delete")
async def remove_order(order_id: int) -> RedirectResponse:
    delete_order(order_id)
    return RedirectResponse(url="/orders", status_code=303)


@app.get("/orders/{order_id}/invoice", response_class=HTMLResponse)
async def invoice(request: Request, order_id: int) -> HTMLResponse:
    order = get_order(order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return templates.TemplateResponse(
        request,
        "invoice.html",
        {
            "order": order,
        },
    )


@app.get("/export.csv")
async def export_csv() -> StreamingResponse:
    orders = list_orders()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(
        [
            "id",
            "customer_name",
            "phone",
            "city",
            "address",
            "items",
            "quantity",
            "cod_amount",
            "status",
            "risk_label",
            "risk_score",
            "notes",
            "created_at",
        ]
    )

    for order in orders:
        writer.writerow(
            [
                order["id"],
                order["customer_name"],
                order["phone"],
                order["city"],
                order["address"],
                order["items"],
                order["quantity"],
                order["cod_amount"],
                order["status"],
                order["risk_label"],
                order["risk_score"],
                order["notes"],
                order["created_at"],
            ]
        )

    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=orderlens_pk_orders.csv"},
    )


@app.get("/api/orders")
async def api_orders() -> dict:
    orders = list_orders()

    return {
        "orders": [dict(order) for order in orders],
        "summary": dashboard_summary(),
    }
