"""
Manless Check-in Kiosk - Demo Application (v5)
Fix: Tombol 'Kembali' dan 'Ya, Lanjutkan' berada di DALAM modal pop up
- Menggunakan st.modal (native Streamlit) agar widget berada di modal (bukan di bawah overlay)
- Saat modal tampil: bar tombol aksi di belakang disembunyikan (tidak dirender) sehingga tidak muncul di luar modal
- OFF print_in_vehicle_mode => ke validation_waiting
- ON  print_in_vehicle_mode => ke passenger_selection
- Gunakan st.rerun() (bukan st.experimental_rerun)

Built with Streamlit
"""

import streamlit as st
import time
import qrcode
import io
from datetime import datetime
import random

# -----------------------------------------------------------------------------
# Page configuration
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Ferry Self Service - Manless Check-in",
    page_icon="🚢",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# -----------------------------------------------------------------------------
# Session State Initialization (defaults)
# -----------------------------------------------------------------------------
defaults = {
    "page": "welcome",
    "booking_data": None,
    "passengers": [],
    "selected_driver": None,
    "driver_candidate_id": None,
    "payment_method": None,
    "validation_status": None,
    # Konteks pembayaran (mis. 'upgrade') untuk menentukan alur lanjutan
    "payment_context": None,
    # Flag untuk menandai alur setelah klik Cetak Boarding Pass
    "post_print_flow": False,
    "pier_number": 6,
    "device_id": "SCI-1",
    "language": "id",
    "error_message": "",
    # Parameter fitur "Cetak Penumpang Dalam Kendaraan" (ON => pilih penumpang; OFF => langsung validasi)
    "print_in_vehicle_mode": False,
    # State untuk modal konfirmasi pada halaman informasi tiket
    "show_confirm_modal": False,
    # State untuk konfirmasi pemilihan pengemudi
    "show_driver_confirm_modal": False,
    # Narasi konfirmasi (parameterized)
    "confirm_popup_text": (
        "Setelah tahap ini, Anda tidak dapat mengubah data. "
        "Apakah Anda yakin data penumpang dan data kendaraan sudah benar?\n\n"
        "*apabila ditemukan ketidaksesuaian data maka Petugas berhak "
        "tidak mengizinkan Anda untuk melanjutkan penyeberangan."
    ),
}

for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# -----------------------------------------------------------------------------
# Sample Booking Data (Demo)
# -----------------------------------------------------------------------------
SAMPLE_BOOKINGS = {
    "0CVASD1": {
        "booking_code": "0CVASD1",
        "vehicle_class": "IV-A",
        "plate_number": "S1234AB",
        "route": "Merak - Bakauheni",
        "service_class": "Express",
        "departure_date": "2025-11-27",
        "departure_time": "08:00",
        "total_passengers": 8,
        "passengers": [
            {"id": 1, "name": "Tn. Ardan Anjung Kusuma", "category": "Dewasa", "age": 35, "is_driver": False},
            {"id": 2, "name": "Tn. Baginda Al Farishi", "category": "Dewasa", "age": 32, "is_driver": False},
            {"id": 3, "name": "Ny. Reza Fahlevi", "category": "Lansia", "age": 65, "is_driver": False},
            {"id": 4, "name": "Nn. Mahardita Gracitra", "category": "Bayi", "age": 2, "is_driver": False},
        ],
    },
    "TEST123": {
        "booking_code": "TEST123",
        "vehicle_class": "III",
        "plate_number": "B9999ZZ",
        "route": "Merak - Bakauheni",
        "service_class": "Reguler",
        "departure_date": "2025-11-27",
        "departure_time": "10:00",
        "total_passengers": 4,
        "passengers": [
            {"id": 1, "name": "Tn. John Doe", "category": "Dewasa", "age": 40, "is_driver": False},
            {"id": 2, "name": "Ny. Jane Doe", "category": "Dewasa", "age": 38, "is_driver": False},
        ],
    },
}


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def navigate_to(page: str):
    st.session_state.page = page
    st.rerun()


def get_current_time():
    return datetime.now().strftime("%H:%M:%S")


def header_branding(title: str):
    st.markdown(
        f"""
        <div class="brand-row">
          <div class="brand-left">
            <div class="brand-bumn">BUMN • Global</div>
            <div class="big-title">{title}</div>
          </div>
          <div class="brand-right">
            <img src="https://via.placeholder.com/110x40?text=growth+quality" style="border:none;border-radius:6px" />
            <img src="https://via.placeholder.com/110x40?text=asdp" style="border:none;border-radius:6px" />
          </div>
        </div>
        <div class="timebar">
          <div class="brand-ferizy">ferizy</div>
          <div class="time">{get_current_time()}</div>
          <div class="device-id">{st.session_state.device_id}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def language_toggle():
    col_lang1, col_lang2 = st.columns([1, 1])
    with col_lang1:
        active = st.session_state.language == "id"
        if st.button("Bahasa Indonesia ✅" if active else "Bahasa Indonesia"):
            st.session_state.language = "id"
            st.rerun()
    with col_lang2:
        active = st.session_state.language == "en"
        if st.button("English ✅" if active else "English"):
            st.session_state.language = "en"
            st.rerun()


# -----------------------------------------------------------------------------
# CSS (layout & styles)
# -----------------------------------------------------------------------------
st.markdown(
    """
<style>
html, body, .main { background:#ffffff; font-family: 'Inter', system-ui, sans-serif; }
.brand-row {
  display:flex;align-items:center;justify-content:space-between;
  padding:6px 10px;border-bottom:2px solid #e5e7eb;
}
.brand-left {display:flex;align-items:center;gap:16px;}
.brand-right {display:flex;align-items:center;gap:16px;}
.brand-bumn {font-weight:800;color:#0f62fe;font-size:20px;}
.big-title {font-size:30px;font-weight:800;color:#111827;}
.brand-ferizy {
  background:linear-gradient(90deg,#00b7ff 0%,#00d084 100%);
  color:#fff;padding:4px 14px;border-radius:6px;font-weight:800;font-size:20px;
}
.device-id {background:#0066ff;color:#fff;padding:4px 14px;border-radius:6px;font-weight:700;font-size:18px;}
.timebar {
  display:flex;justify-content:space-between;align-items:center;
  margin:10px 0 25px;border-radius:8px;padding:8px 16px;
  background:linear-gradient(90deg,#00b7ff 0%,#00d084 100%);color:#fff;font-weight:700;
}
.timebar .time {font-size:22px;font-weight:800;}

/* Kiosk frame */
.kiosk-frame {
  border:8px solid #f2c200;border-radius:8px;padding:25px 28px 28px;background:#fff;
  box-shadow:0 4px 12px rgba(0,0,0,.06);
}
.ticket-info-box {
  background:#f1f2f4;border-radius:32px;padding:24px 34px;font-size:18px;
  display:grid;grid-template-columns: 1fr 1fr;gap:10px 30px;margin-bottom:30px;border:1px solid #e2e4e7;
}
.ticket-info-box div span.label {font-weight:700;display:inline-block;width:140px;color:#111827;}
.ticket-info-title {text-align:center;font-size:28px;font-weight:800;margin-bottom:18px;}

.passenger-list-wrapper {border:2px solid #d1d5db;border-radius:6px;background:#f8f9fa;max-height:300px;overflow-y:auto;margin-bottom:28px;}
.passenger-row {display:flex;justify-content:space-between;align-items:center;padding:10px 14px;font-size:17px;font-weight:600;border-bottom:1px solid #e5e7eb;background:#f5f5f5;}
.passenger-row:nth-child(even){background:#ececec;}

/* Right info panel */
.info-panel {border:2px solid #9acd32;border-radius:8px;padding:14px 16px;font-size:14px;line-height:1.4;}
.info-panel h4 {font-size:18px;font-weight:800;margin:0 0 10px;text-decoration:underline;}
.info-panel ol {margin-left:18px;padding-left:4px;}
.info-panel li {margin-bottom:10px;font-weight:500;}
.highlight {background:#fff59d;padding:2px 4px;border-radius:4px;}
</style>
""",
    unsafe_allow_html=True,
)


# -----------------------------------------------------------------------------
# Pages
# -----------------------------------------------------------------------------
def welcome_page():
    header_branding("Homescreen Self Check-in System Pengguna Jasa")
    st.markdown("<br>", unsafe_allow_html=True)
    c = st.container()
    with c:
        st.markdown("<h1 style='text-align:center;font-size:100px;'>🚢</h1>", unsafe_allow_html=True)
        st.markdown("<h2 style='text-align:center;font-size:56px;font-weight:800;'>Selamat Datang</h2>", unsafe_allow_html=True)
        st.markdown(
            "<p style='text-align:center;font-size:24px;'>Silahkan klik tombol di bawah untuk memulai Check-In Mandiri</p>",
            unsafe_allow_html=True,
        )
        if st.button("Mulai Check-In", type="primary", use_container_width=True):
            navigate_to("booking_code")


def booking_code_page():
    header_branding("Homescreen Self Check-in System Pengguna Jasa")
    language_toggle()
    st.markdown("<br>", unsafe_allow_html=True)

    left, mid, right = st.columns([0.9, 2.2, 1.3])

    with left:
        st.markdown(
            """
            <div style="background:#0f172a;color:#fff;border-radius:16px;
                 padding:18px;min-height:250px;display:flex;flex-direction:column;
                 align-items:center;justify-content:center;gap:10px;">
              <div style="font-size:20px;font-weight:700;text-align:center;">GIF / VIDEO</div>
              <div style="font-size:18px;">Scan QR Ticket</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with mid:
        st.markdown(
            "<div style='font-size:28px;font-weight:800;margin-bottom:8px;'>Kode Booking</div>",
            unsafe_allow_html=True,
        )
        placeholder_text = (
            "scan tiket / klik untuk memunculkan keyboard"
            if st.session_state.language == "id"
            else "scan ticket / click to open keyboard"
        )
        booking_code = st.text_input("Kode Booking", "", placeholder=placeholder_text, label_visibility="collapsed")
        col_in, col_btn = st.columns([4, 1])
        with col_btn:
            if st.button("🔍 Cari", use_container_width=True):
                code = booking_code.strip().upper()
                if code and code in SAMPLE_BOOKINGS:
                    st.session_state.booking_data = SAMPLE_BOOKINGS[code]
                    st.session_state.passengers = st.session_state.booking_data["passengers"].copy()
                    navigate_to("ticket_info")
                else:
                    st.session_state.error_message = "Kode Booking Tidak Ditemukan"
                    navigate_to("error")

        st.markdown(
            "<div style='background:#e5e7eb;border-radius:18px;padding:18px;min-height:220px;display:flex;align-items:center;justify-content:center;font-size:26px;font-weight:700;margin-top:22px;'>IKLAN/BANNER INFORMASI</div>",
            unsafe_allow_html=True,
        )
        st.info("Demo: gunakan 0CVASD1 atau TEST123")

    with right:
        st.markdown(
            """
        <div class="info-panel">
          <h4>KETERANGAN:</h4>
          <ol>
            <li>Halaman utama + scan QR.</li>
            <li>Textbox input memunculkan keyboard.</li>
            <li>Pilihan bahasa Indonesia / English.</li>
            <li>Hasil scan otomatis proses Cari.</li>
            <li>Banner Iklan parameterized.</li>
          </ol>
        </div>
        """,
            unsafe_allow_html=True,
        )

    if st.button("⬅️ Kembali"):
        navigate_to("welcome")


def error_page():
    header_branding("Homescreen Self Check-in System Pengguna Jasa")
    st.error(f"⚠️ {st.session_state.error_message}")
    if st.button("Kembali"):
        navigate_to("booking_code")


# ----------------- INFORMASI TIKET + KONFIRMASI (st.modal) -----------------
def ticket_info_page():
    header_branding("Halaman Informasi Tiket Self-Checkin Pengguna Jasa")
    booking = st.session_state.booking_data
    if not booking:
        st.warning("Tidak ada data booking. Kembali ke pencarian.")
        if st.button("Kembali"):
            navigate_to("booking_code")
        return

    col_main, col_info = st.columns([3.3, 1.4])

    with col_main:
        st.markdown("<div class='kiosk-frame'>", unsafe_allow_html=True)

        # Title
        st.markdown("<div class='ticket-info-title'>Informasi Tiket</div>", unsafe_allow_html=True)

        # Info box (two columns)
        st.markdown("<div class='ticket-info-box'>", unsafe_allow_html=True)
        st.markdown(
            f"<div><span class='label'>Kode Booking</span>: {booking['booking_code']}</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<div><span class='label'>Nomor Polisi</span>: {booking['plate_number']}</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<div><span class='label'>Golongan</span>: {booking['vehicle_class']}</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<div><span class='label'>Penumpang</span>: {len(st.session_state.passengers)} orang</div>",
            unsafe_allow_html=True,
        )
        st.markdown(f"<div><span class='label'>Lintasan</span>: {booking['route']}</div>", unsafe_allow_html=True)
        st.markdown(
            f"<div><span class='label'>Kelas Layanan</span>: {booking['service_class']}</div>",
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

        # Passenger list label
        st.markdown(
            "<div style='font-size:24px;font-weight:800;margin-bottom:14px;'>Data Penumpang</div>",
            unsafe_allow_html=True,
        )

        # Passenger list
        st.markdown("<div class='passenger-list-wrapper'>", unsafe_allow_html=True)
        if len(st.session_state.passengers) == 0:
            st.markdown("<div style='padding:12px;'>Tidak ada penumpang</div>", unsafe_allow_html=True)
        else:
            for i, p in enumerate(st.session_state.passengers):
                row_cols = st.columns([5, 1])
                with row_cols[0]:
                    st.markdown(
                        f"<div class='passenger-row'>{i+1}. {p['name']} ({p['category']})</div>",
                        unsafe_allow_html=True,
                    )
                with row_cols[1]:
                    if st.button("🗑️ Hapus", key=f"del_passenger_{p['id']}"):
                        st.session_state.passengers = [x for x in st.session_state.passengers if x["id"] != p["id"]]
                        st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

        # Info mismatch jumlah penumpang + demo selector hasil validasi
        booking_total = int(booking.get("total_passengers", len(st.session_state.passengers)))
        kiosk_total = len(st.session_state.passengers)
        if kiosk_total != booking_total:
            st.markdown(
                f"<div style='margin:8px 0 4px;font-weight:800;'>Ringkasan Jumlah Penumpang • Scan: {booking_total} • Saat ini: {kiosk_total}</div>",
                unsafe_allow_html=True,
            )
            if kiosk_total > booking_total:
                st.markdown(
                    "<div style='background:#fee2e2;color:#991b1b;padding:12px 16px;border-radius:10px;margin-bottom:8px;'>Jumlah penumpang saat ini lebih BANYAK dari tiket. <b>Akan diproses sebagai Naik Golongan (Penambahan Penumpang)</b>. Setelah validasi, sistem akan meminta Anda memilih <b>metode pembayaran</b>. <br/><b>Perkiraan kurang bayar: Rp150.000</b></div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    "<div style='background:#e0f2fe;color:#0c4a6e;padding:12px 16px;border-radius:10px;margin-bottom:8px;'>Jumlah penumpang saat ini lebih SEDIKIT dari tiket. <b>akan diproses sebagai Turun Golongan (Pengurangan Penumpang)</b>. Setelah validasi, sistem akan menampilkan <b>informasi pengembalian dana</b>. <br/>Hubungi Call Center 021 191 atau WhatsApp 0811-1021-191 untuk proses refund.</div>",
                    unsafe_allow_html=True,
                )

        with st.expander("Demo: Paksa Hasil Validasi", expanded=False):
            opt2 = st.radio(
                "Pilih hasil",
                options=["(acak)", "approved", "upgrade", "downgrade"],
                index=0,
                horizontal=True,
                key="demo_ticket_radio",
            )
            if opt2 == "(acak)":
                st.session_state.forced_validation_result = None
            else:
                st.session_state.forced_validation_result = opt2

        # Action Buttons Row
        if not st.session_state.show_confirm_modal:
            # Render bar tombol hanya jika modal TIDAK aktif (menghindari tombol di luar modal)
            col_back, col_add, col_continue = st.columns(3)
            with col_back:
                if st.button("⬅️ Kembali", key="btn_back", use_container_width=True):
                    navigate_to("booking_code")
            with col_add:
                if st.button("➕ Tambah Penumpang", key="btn_add", use_container_width=True):
                    new_id = max([p["id"] for p in st.session_state.passengers] + [0]) + 1
                    demo_passenger = {
                        "id": new_id,
                        "name": f"Penumpang Baru {new_id}",
                        "category": "Dewasa",
                        "age": 30,
                        "is_driver": False,
                    }
                    st.session_state.passengers.append(demo_passenger)
                    st.rerun()
            with col_continue:
                # Klik Lanjutkan → tampilkan modal konfirmasi
                if st.button("➡️ Lanjutkan", key="btn_continue", use_container_width=True, type="primary"):
                    st.session_state.show_confirm_modal = True
                    st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)  # end kiosk-frame

    with col_info:
        st.markdown(
            """
        <div class="info-panel">
          <h4>KETERANGAN:</h4>
          <ol>
            <li><span class="highlight">Halaman ini berisi informasi tiket dan manifest penumpang</span>.</li>
            <li><span class="highlight">Klik Lanjutkan akan membuka pop up konfirmasi</span> yang narasinya bisa diubah melalui <code>st.session_state.confirm_popup_text</code>.</li>
            <li>Jika klik <b>Kembali</b> pada pop up → hanya menutup pop up.</li>
            <li>Jika klik <b>Ya, Lanjutkan</b>:
              <ul>
                <li><b>OFF</b> (Cetak Pnp Dalam Kendaraan) → lanjut <b>validasi golongan</b>.</li>
                <li><b>ON</b> → lanjut <b>pemilihan penumpang dalam kendaraan</b>.</li>
              </ul>
            </li>
          </ol>
        </div>
        """,
            unsafe_allow_html=True,
        )

    # Confirmation UI (fallback without st.modal for broader compatibility)
    if st.session_state.show_confirm_modal:
        st.markdown("""
            <div style="
                position:relative; border:3px solid #0f62fe; border-radius:12px; padding:18px; 
                background:#ffffff; box-shadow:0 8px 24px rgba(0,0,0,.15); margin-top:12px;">
            </div>
        """, unsafe_allow_html=True)
        box = st.container()
        with box:
            st.markdown("<div style='text-align:center;font-size:64px;'>⚠️</div>", unsafe_allow_html=True)
            st.markdown(
                "<h3 style='text-align:center;margin-top:-12px;'>Konfirmasi Pilihan</h3>",
                unsafe_allow_html=True,
            )
            st.write(st.session_state.confirm_popup_text)

            col_m1, col_m2 = st.columns(2)
            with col_m1:
                if st.button("Kembali", use_container_width=True, key="modal_btn_back"):
                    st.session_state.show_confirm_modal = False
                    st.rerun()
            with col_m2:
                if st.button("Ya, Lanjutkan", type="primary", use_container_width=True, key="modal_btn_next"):
                    st.session_state.show_confirm_modal = False
                    # Setelah konfirmasi, lanjut ke halaman pilih pengemudi
                    navigate_to("driver_selection")


def driver_selection_page():
    header_branding("Pilih Pengemudi")
    st.markdown("<h2 style='font-weight:800;'>Pilih Pengemudi</h2>", unsafe_allow_html=True)
    # Pencarian
    query = st.text_input("Cari Penumpang", key="driver_search", placeholder="Cari Penumpang", label_visibility="collapsed")

    # Urutkan berdasarkan nama, filter dengan query
    all_psg = st.session_state.passengers
    def _key_name(p):
        return p.get("name", "").lower()
    filtered = sorted(
        [p for p in all_psg if (query.lower() in p.get("name", "").lower())],
        key=_key_name,
    )

    box = st.container()
    with box:
        if len(filtered) == 0:
            st.info("Tidak ada hasil. Ubah kata kunci pencarian.")
        else:
            for idx, p in enumerate(filtered, start=1):
                col_l, col_r = st.columns([6, 1])
                with col_l:
                    label = f"{idx}. {p['name']} ({p['category']})"
                    if p.get("is_driver"):
                        label += " — Terpilih"
                    st.markdown(f"<div class='passenger-row'>{label}</div>", unsafe_allow_html=True)
                with col_r:
                    disabled = p.get("is_driver", False)
                    if st.button("Pilih", key=f"pick_driver_{p['id']}", disabled=disabled):
                        st.session_state.driver_candidate_id = p["id"]
                        st.session_state.show_driver_confirm_modal = True
                        st.rerun()

    # Konfirmasi pemilihan pengemudi (fallback container)
    if st.session_state.show_driver_confirm_modal:
        c = st.container()
        with c:
            st.markdown("<div style='text-align:center;font-size:56px;'>👤</div>", unsafe_allow_html=True)
            st.markdown(
                "<h3 style='text-align:center;margin-top:-12px;'>Apakah anda yakin data Pengemudi yang anda pilih sudah benar?</h3>",
                unsafe_allow_html=True,
            )
            col_b1, col_b2 = st.columns(2)
            with col_b1:
                if st.button("Tidak", key="drv_no", use_container_width=True):
                    st.session_state.show_driver_confirm_modal = False
                    st.session_state.driver_candidate_id = None
                    st.rerun()
            with col_b2:
                if st.button("Ya", key="drv_yes", type="primary", use_container_width=True):
                    cand_id = st.session_state.driver_candidate_id
                    if cand_id is not None:
                        # Pastikan hanya satu pengemudi
                        for pp in st.session_state.passengers:
                            pp["is_driver"] = (pp["id"] == cand_id)
                        # Simpan data pengemudi yang dipilih
                        st.session_state.selected_driver = next((pp for pp in st.session_state.passengers if pp["id"] == cand_id), None)
                    st.session_state.show_driver_confirm_modal = False
                    st.session_state.driver_candidate_id = None
                    navigate_to("boarding_pass_confirmation")

    if st.button("⬅️ Kembali"):
        navigate_to("ticket_info")


def data_confirmation_page():
    header_branding("Konfirmasi Data")
    st.markdown("<h2 style='font-weight:800;'>Konfirmasi Pilihan</h2>", unsafe_allow_html=True)
    st.warning("Apakah Anda yakin data penumpang dan data kendaraan sudah benar?")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Kembali"):
            navigate_to("ticket_info")
    with col2:
        if st.button("Ya, Lanjutkan", type="primary"):
            navigate_to("validation_waiting")


def validation_waiting_page():
    header_branding("Validasi Golongan")
    st.markdown("<h2 style='font-weight:800;'>Proses Validasi Golongan</h2>", unsafe_allow_html=True)
    # Small on-screen toggle for demo outcome
    with st.expander("Demo: Paksa Hasil Validasi", expanded=False):
        opt = st.radio(
            "Pilih hasil",
            options=["(acak)", "approved", "upgrade", "downgrade"],
            index=0,
            horizontal=True,
            key="demo_validation_radio",
        )
        if opt == "(acak)":
            st.session_state.forced_validation_result = None
        else:
            st.session_state.forced_validation_result = opt
    prog = st.progress(0)
    for i in range(100):
        time.sleep(0.05)
        prog.progress(i + 1)
    # Deteksi mismatch jumlah penumpang antara tiket dan kiosk
    booking = st.session_state.get("booking_data") or {}
    booking_total = int(booking.get("total_passengers", len(st.session_state.passengers or [])))
    kiosk_total = len(st.session_state.passengers or [])
    passenger_mismatch = None
    if kiosk_total > booking_total:
        passenger_mismatch = "upgrade"
    elif kiosk_total < booking_total:
        passenger_mismatch = "downgrade"

    # Jika ada mismatch, utamakan hasil sesuai mismatch; jika tidak, gunakan nilai paksa (demo) atau acak
    result = passenger_mismatch or st.session_state.get("forced_validation_result") or random.choice(["approved", "upgrade", "downgrade"])
    # Simpan status terakhir
    st.session_state.validation_status = result
    if result == "approved":
        # Jika ini alur setelah klik Cetak BP → lanjut cetak; selain itu langsung sukses
        if st.session_state.post_print_flow:
            navigate_to("print_loading")
        else:
            navigate_to("checkin_success")
    elif result == "upgrade":
        navigate_to("class_upgrade")
    else:
        navigate_to("class_downgrade")


def class_upgrade_page():
    header_branding("Validasi Golongan")
    st.markdown("<h2 style='font-weight:800;'>Golongan Tidak Sesuai!</h2>", unsafe_allow_html=True)

    with st.container():
        st.markdown("<div style='text-align:center;font-size:56px;'>❗</div>", unsafe_allow_html=True)
        st.markdown(
            "<div style='text-align:center;font-size:20px;font-weight:700;margin-bottom:8px;'>Golongan Awal : IV A  ➜  Golongan Akhir : V A</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div style='background:#fee2e2;color:#991b1b;padding:12px 16px;border-radius:10px;text-align:center;margin-bottom:10px;'>Silakan lakukan pembayaran untuk dapat melakukan proses check-in.</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div style='font-size:22px;font-weight:800;margin:6px 0;'>Kurang Bayar Rp150.000</div>",
            unsafe_allow_html=True,
        )
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Batalkan", use_container_width=True):
                # Check-in gagal → kembali ke halaman utama
                st.session_state.post_print_flow = False
                navigate_to("welcome")
        with col2:
            if st.button("Ya, lanjutkan", type="primary", use_container_width=True):
                st.session_state.payment_context = "upgrade"
                navigate_to("payment_method")


def class_downgrade_page():
    header_branding("Validasi Golongan")
    st.markdown("<h2 style='font-weight:800;'>Golongan Tidak Sesuai!</h2>", unsafe_allow_html=True)

    with st.container():
        st.markdown("<div style='text-align:center;font-size:56px;'>❗</div>", unsafe_allow_html=True)
        st.markdown(
            "<div style='text-align:center;font-size:20px;font-weight:700;margin-bottom:8px;'>Golongan Awal : V A  ➜  Golongan Akhir : IV A</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div style='background:#fee2e2;color:#991b1b;padding:12px 16px;border-radius:10px;text-align:center;margin-bottom:10px;'>Silakan lanjutkan untuk dapat melakukan proses check-in.</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div style='background:#e0f2fe;color:#0c4a6e;padding:12px 16px;border-radius:10px;text-align:center;margin-bottom:10px;'>Untuk mengajukan pengembalian dana atas kelebihan bayar silakan hubungi kami: <br/>☎️ Call Center 021 191<br/>💬 WhatsApp 0811-1021-191</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div style='font-size:22px;font-weight:800;margin:6px 0;'>Lebih Bayar Rp150.000</div>",
            unsafe_allow_html=True,
        )
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Batalkan", use_container_width=True):
                st.session_state.post_print_flow = False
                navigate_to("welcome")
        with col2:
            if st.button("Ya, lanjutkan", type="primary", use_container_width=True):
                # Lanjut alur: jika ini paska cetak → cetak, jika bukan → sukses langsung
                if st.session_state.post_print_flow:
                    navigate_to("print_loading")
                else:
                    navigate_to("checkin_success")


def payment_method_page():
    header_branding("Pembayaran")
    st.markdown("<h2 style='font-weight:800;'>Pilih Metode Pembayaran</h2>", unsafe_allow_html=True)
    with st.container():
        cols = st.columns(3)
        with cols[0]:
            if st.button("Virtual Account", use_container_width=True):
                st.session_state.payment_method = "Virtual Account"
                navigate_to("payment_process")
            st.caption("BCA, BRI, BNI, Mandiri, BTN, dll")
        with cols[1]:
            if st.button("E-Wallet", use_container_width=True):
                st.session_state.payment_method = "E-Wallet"
                navigate_to("payment_process")
            st.caption("Dana, OVO, LinkAja, ShopeePay, dll")
        with cols[2]:
            if st.button("Kartu Prepaid", use_container_width=True):
                st.session_state.payment_method = "Kartu Prepaid"
                navigate_to("payment_process")
            st.caption("Brizzi, TapCash, Flazz, E-Money")
    if st.button("Kembali"):
        navigate_to("class_upgrade")


def payment_process_page():
    header_branding("Pembayaran")
    st.markdown("<h2 style='font-weight:800;'>Selesaikan Pembayaran</h2>", unsafe_allow_html=True)
    method = st.session_state.payment_method
    if method in ("QRIS", "E-Wallet"):
        st.info("Silahkan scan QR Code di bawah untuk membayar via QRIS")
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data("QRIS_PAYMENT_DEMO_150000")
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        st.image(buf, width=220)
    else:
        st.info(f"Metode {method} terpilih. Lanjutkan sesuai instruksi.")
    if st.button("Ya, Lanjutkan", type="primary"):
        st.success("Pembayaran berhasil!")
        time.sleep(0.6)
        if st.session_state.payment_context == "upgrade":
            # Setelah bayar upgrade: cetak receipt terbaru lalu lanjut alur
            st.session_state.payment_context = None
            if st.session_state.post_print_flow:
                navigate_to("print_loading")
            else:
                navigate_to("boarding_pass_confirmation")
        else:
            navigate_to("boarding_pass_confirmation")


def boarding_pass_confirmation_page():
    header_branding("Boarding Pass")
    st.markdown("<h2 style='font-weight:800;'>Apakah Anda Ingin Mencetak Boarding Pass Penumpang Lainnya Selain Pengemudi?</h2>", unsafe_allow_html=True)
    other = len([p for p in st.session_state.passengers if not p.get("is_driver")])
    st.write(f"({other} penumpang lainnya)")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Tidak"):
            navigate_to("checkin_success")
    with col2:
        if st.button("Ya, Lanjutkan", type="primary"):
            navigate_to("passenger_selection")


def passenger_selection_page():
    header_branding("Pilih Penumpang")
    st.markdown("<h2 style='font-weight:800;'>Pilih Data Penumpang</h2>", unsafe_allow_html=True)

    # Pencarian
    q = st.text_input("Cari Penumpang", key="psel_search", placeholder="Cari Penumpang", label_visibility="collapsed")

    # Urutkan by name; filter non-driver for selection
    ps = sorted(st.session_state.passengers, key=lambda p: p.get("name", "").lower())
    filtered = [p for p in ps if (q.lower() in p.get("name", "").lower())]

    # Tombol pilih semua
    right = st.columns([6,1])[1]
    with right:
        if st.button("Pilih Semua"):
            for p in filtered:
                if not p.get("is_driver", False):
                    st.session_state[f"psel_{p['id']}"] = True

    # Daftar dengan checkbox
    selected_count = 0
    for idx, p in enumerate(filtered, start=1):
        key = f"psel_{p['id']}"
        default_val = st.session_state.get(key, p.get("is_driver", False))
        checked = st.checkbox(
            f"{idx}. {p['name']} ({p['category']})",
            value=default_val,
            disabled=p.get("is_driver", False),
            key=key,
        )
        if checked and not p.get("is_driver", False):
            selected_count += 1

    total_non_driver = len([p for p in ps if not p.get("is_driver", False)])
    st.caption(f"Data terpilih: {selected_count} dari {total_non_driver} Penumpang")

    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("⬅️ Kembali"):
            navigate_to("boarding_pass_confirmation")
    with col2:
        if st.button("🚫 Batalkan Check-In"):
            navigate_to("welcome")
    with col3:
        if st.button("🖨️ Cetak Boarding Pass", type="primary"):
            # Set alur paska cetak: validasi golongan → loading cetak → check-in berhasil → dermaga
            st.session_state.post_print_flow = True
            navigate_to("validation_waiting")


def print_loading_page():
    header_branding("Proses Cetak Boarding Pass")
    st.markdown("<h2 style='font-weight:800;'>Proses Cetak Boarding Pass</h2>", unsafe_allow_html=True)
    prog = st.progress(0)
    # Simulasi loading hingga 3 detik
    for i in range(100):
        time.sleep(0.03)
        prog.progress(i + 1)
    # Selesai proses cetak → lanjut ke check-in berhasil
    navigate_to("checkin_success")


def checkin_success_page():
    header_branding("Selesai")
    st.markdown("<h2 style='font-weight:800;'>Check-In Berhasil</h2>", unsafe_allow_html=True)
    st.success("Silahkan ambil Boarding Pass A dan B pada tempat yang telah disediakan")

    # BUKAN per-penumpang: tampilkan 2 lembar generic (A & B).
    st.markdown("<h4 style='font-weight:800;margin-top:8px;'>Boarding Pass</h4>", unsafe_allow_html=True)
    cols = st.columns(2)
    bp_url = "https://placehold.co/420x220?text=Boarding%20Pass&font=source-sans-pro"
    with cols[0]:
        st.image(bp_url, caption="Boarding Pass A", use_container_width=True)
    with cols[1]:
        st.image(bp_url, caption="Boarding Pass B", use_container_width=True)

    # Jika terjadi pembayaran (upgrade), tampilkan receipt terbaru
    # if st.session_state.get("payment_method"):
    #     st.markdown("<h4 style='font-weight:800;margin-top:18px;'>Receipt Pembayaran</h4>", unsafe_allow_html=True)
    #     st.image("https://placehold.co/420x220?text=Receipt&font=source-sans-pro", use_container_width=True)

    # Progress kecil untuk pengalaman VO
    prog = st.progress(0)
    for i in range(100):
        time.sleep(0.01)
        prog.progress(i + 1)

    if st.button("Lihat Informasi Dermaga", type="primary"):
        # Reset flag alur cetak setelah sukses
        st.session_state.post_print_flow = False
        navigate_to("pier_information")


def pier_information_page():
    header_branding("Informasi Dermaga")
    st.markdown("<h2 style='text-align:center;font-weight:800;'>Silahkan Menuju</h2>", unsafe_allow_html=True)
    st.markdown(
        f"<h1 style='text-align:center;font-size:64px;color:#0066ff;'>Dermaga {st.session_state.pier_number}</h1>",
        unsafe_allow_html=True,
    )
    st.info("Kapal: KMP Portlink III • Boarding 08:30 • Keberangkatan 09:00")
    st.caption("Akan kembali ke halaman awal dalam beberapa detik.")
    time.sleep(5)
    navigate_to("welcome")


# -----------------------------------------------------------------------------
# Router
# -----------------------------------------------------------------------------
def main():
    page = st.session_state.page
    if page == "welcome":
        welcome_page()
    elif page == "booking_code":
        booking_code_page()
    elif page == "error":
        error_page()
    elif page == "ticket_info":
        ticket_info_page()
    elif page == "data_confirmation":
        data_confirmation_page()
    elif page == "driver_selection":
        driver_selection_page()
    elif page == "validation_waiting":
        validation_waiting_page()
    elif page == "class_upgrade":
        class_upgrade_page()
    elif page == "class_downgrade":
        class_downgrade_page()
    elif page == "payment_method":
        payment_method_page()
    elif page == "payment_process":
        payment_process_page()
    elif page == "boarding_pass_confirmation":
        boarding_pass_confirmation_page()
    elif page == "passenger_selection":
        passenger_selection_page()
    elif page == "print_loading":
        print_loading_page()
    elif page == "checkin_success":
        checkin_success_page()
    elif page == "pier_information":
        pier_information_page()


if __name__ == "__main__":
    main()