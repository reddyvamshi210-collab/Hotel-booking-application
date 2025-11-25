from flask import Flask, render_template, request, redirect, url_for, session
from datetime import datetime
import urllib.parse
import random

app = Flask(__name__)
app.secret_key = "super_secret_key_change_me"  # needed for session (login)

OWNER_PHONE = "6302025250"  # owner mobile for login

# Rooms data with prices
ROOMS = {
    "First Floor": [
        {"code": "G1", "type": "AC Room", "price": 3000},
        {"code": "G2", "type": "AC Room", "price": 3000},
        {"code": "G3", "type": "AC Room", "price": 3000},
        {"code": "Party Room 1", "type": "Party Hall", "price": 6000},
        {"code": "Party Room 2", "type": "Party Hall", "price": 6000},
    ],
    "Second Floor": [
        {"code": "101", "type": "Standard Room", "price": 2000},
        {"code": "102", "type": "Standard Room", "price": 2000},
        {"code": "103", "type": "Standard Room", "price": 2000},
        {"code": "104", "type": "Standard Room", "price": 2000},
        {"code": "105", "type": "Standard Room", "price": 2000},
        {"code": "106", "type": "Standard Room", "price": 2000},
        {"code": "107", "type": "Standard Room", "price": 2000},
        {"code": "108", "type": "Standard Room", "price": 2000},
        {"code": "109", "type": "Standard Room", "price": 2000},
        {"code": "110", "type": "Standard Room", "price": 2000},
    ],
    "Third Floor": [
        {"code": "201", "type": "Standard Room", "price": 2200},
        {"code": "202", "type": "Standard Room", "price": 2200},
        {"code": "203", "type": "Standard Room", "price": 2200},
        {"code": "204", "type": "Standard Room", "price": 2200},
        {"code": "205", "type": "Standard Room", "price": 2200},
        {"code": "206", "type": "Standard Room", "price": 2200},
        {"code": "207", "type": "Standard Room", "price": 2200},
        {"code": "208", "type": "Standard Room", "price": 2200},
        {"code": "209", "type": "Standard Room", "price": 2200},
        {"code": "210", "type": "Standard Room", "price": 2200},
    ],
}

# Simple in-memory "database"
bookings = []

# Room status map: room_code -> "available" | "booked" | "occupied"
ROOM_STATUS = {}
for floor, floor_rooms in ROOMS.items():
    for r in floor_rooms:
        ROOM_STATUS[r["code"]] = "available"


def get_all_rooms_with_status():
    """Return flat list of all rooms with status."""
    all_rooms = []
    for floor, floor_rooms in ROOMS.items():
        for r in floor_rooms:
            status = ROOM_STATUS.get(r["code"], "available")
            all_rooms.append({
                "code": r["code"],
                "type": r["type"],
                "floor": floor,
                "price": r["price"],
                "status": status
            })
    return all_rooms


def get_rooms_by_floor_with_status():
    """Return dict: { floor: [rooms...] } with status."""
    data = {}
    for floor, floor_rooms in ROOMS.items():
        data[floor] = []
        for r in floor_rooms:
            status = ROOM_STATUS.get(r["code"], "available")
            data[floor].append({
                "code": r["code"],
                "type": r["type"],
                "price": r["price"],
                "status": status
            })
    return data


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/book", methods=["GET", "POST"])
def book():
    if request.method == "POST":
        guest_name = request.form.get("guest_name")
        guest_phone = request.form.get("guest_phone")
        floor = request.form.get("floor")
        room_code = request.form.get("room_code")
        checkin = request.form.get("checkin")
        checkout = request.form.get("checkout")

        # Find room price
        room_price = None
        for fl, floor_rooms in ROOMS.items():
            for r in floor_rooms:
                if r["code"] == room_code:
                    room_price = r["price"]
                    break
            if room_price is not None:
                break

        booking = {
            "guest_name": guest_name,
            "guest_phone": guest_phone,
            "floor": floor,
            "room_code": room_code,
            "checkin": checkin,
            "checkout": checkout,
            "price": room_price,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        bookings.append(booking)

        # When a booking is created, mark the room as booked (if not already occupied)
        current_status = ROOM_STATUS.get(room_code, "available")
        if current_status == "available":
            ROOM_STATUS[room_code] = "booked"

        # WhatsApp message to owner (6302025250)
        msg_text = (
            "New Booking Confirmation - Sri NR Grand Inn\n"
            f"Guest: {guest_name}\n"
            f"Phone: {guest_phone}\n"
            f"Floor: {floor}\n"
            f"Room: {room_code}\n"
            f"Price per night: ₹{room_price}\n"
            f"Check-in: {checkin}\n"
            f"Check-out: {checkout}\n"
            "Please confirm the booking."
        )
        msg = urllib.parse.quote(msg_text)
        whatsapp_url = f"https://wa.me/916302025250?text={msg}"

        room_status = get_all_rooms_with_status()
        unavailable_codes = {r["code"] for r in room_status if r["status"] != "available"}

        return render_template(
            "book.html",
            rooms=ROOMS,
            success=True,
            booking=booking,
            whatsapp_url=whatsapp_url,
            room_status=room_status,
            unavailable_codes=unavailable_codes
        )

    room_status = get_all_rooms_with_status()
    unavailable_codes = {r["code"] for r in room_status if r["status"] != "available"}

    return render_template(
        "book.html",
        rooms=ROOMS,
        success=False,
        room_status=room_status,
        unavailable_codes=unavailable_codes
    )


# ---------- OWNER LOGIN WITH RANDOM 4-DIGIT OTP ----------

@app.route("/owner-login", methods=["GET", "POST"])
def owner_login():
    error = None
    otp_to_show = None

    if request.method == "POST":
        phone = request.form.get("phone")
        otp_entered = request.form.get("otp")
        stored_otp = session.get("owner_otp")

        if phone == OWNER_PHONE and stored_otp and otp_entered == stored_otp:
            session["owner_logged_in"] = True
            session.pop("owner_otp", None)  # clear OTP after success
            return redirect(url_for("owner"))
        else:
            error = "Invalid phone number or OTP. A new OTP has been generated."
            new_otp = f"{random.randint(1000, 9999)}"
            session["owner_otp"] = new_otp
            otp_to_show = new_otp

    else:  # GET request – generate first OTP
        new_otp = f"{random.randint(1000, 9999)}"
        session["owner_otp"] = new_otp
        otp_to_show = new_otp

    return render_template(
        "owner_login.html",
        error=error,
        otp=otp_to_show,
        owner_phone=OWNER_PHONE
    )


@app.route("/owner", methods=["GET", "POST"])
def owner():
    if not session.get("owner_logged_in"):
        return redirect(url_for("owner_login"))

    # Handle status updates from owner
    if request.method == "POST":
        for floor, floor_rooms in ROOMS.items():
            for r in floor_rooms:
                field_name = f"status_{r['code']}"
                new_status = request.form.get(field_name)
                if new_status in ("available", "booked", "occupied"):
                    ROOM_STATUS[r["code"]] = new_status

    rooms_by_floor = get_rooms_by_floor_with_status()
    return render_template("owner.html", bookings=bookings, rooms_by_floor=rooms_by_floor)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
