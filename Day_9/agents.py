from tools import llm, MENU, get_price, is_open, search_faq, save_order, send_email

def operations(state: dict) -> dict:
    o = state["order"]
    save_order(o)
    invoice = (f"INVOICE · Sweet Crumbs Home Bakery\n{o['name']} · {o['qty']} x {o['item']}"
               f"{' (eggless)' if o['eggless'] else ''} · pickup {o['date']}\nTotal: Rs {o['total']}")
    send_email(os.environ["OWNER_EMAIL"], f"Invoice: {o['name']} · Rs {o['total']}", invoice)   # new
    log.info("operations: saved and invoiced Rs %s", o["total"])
    return {"invoice": invoice, "reply": f"Confirmed, {o['name']}!\n{invoice}",
            "done": state.get("done", []) + ["operations"]}