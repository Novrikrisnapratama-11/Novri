from flask import Flask, render_template, request, redirect, url_for, flash, send_file
import mysql.connector
from fpdf import FPDF

app = Flask(__name__)
app.secret_key = "novri123"

db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'rapot_novri'
}

def get_db_connection():
    return mysql.connector.connect(**db_config)

def generate_id_nilai():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id_nilai FROM nilai_novri ORDER BY id_nilai DESC LIMIT 1")
    last = cursor.fetchone()

    if last:
        nomor = int(last[0].replace("NP", ""))
        new_id = f"NP{nomor+1:03d}"
    else:
        new_id = "NP001"

    cursor.close()
    conn.close()
    return new_id

@app.route('/')
def index():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT a.id_nilai, a.nis, b.nama, c.nama_mapel,
               a.nilai_tugas, a.nilai_uts, a.nilai_uas,
               a.deskripsi, a.semester, a.tahun_ajaran,
               ROUND((a.nilai_tugas + a.nilai_uts + a.nilai_uas)/3,2) AS nilai_akhir
        FROM nilai_novri a
        JOIN siswa_novri b ON a.nis=b.nis
        JOIN mapel_novri c ON a.id_mapel=c.id_mapel
    """)

    data = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('index.html', siswa=data)

@app.route('/Tambah', methods=['GET', 'POST'])
def Tambah():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT nis, nama FROM siswa_novri")
    siswa = cursor.fetchall()

    cursor.execute("SELECT id_mapel, nama_mapel FROM mapel_novri")
    mapel = cursor.fetchall()

    if request.method == 'POST':
        id_nilai = generate_id_nilai()
        nis = request.form['nis']
        id_mapel = request.form['id_mapel']
        nilai_tugas = request.form['nilai_tugas']
        nilai_uts = request.form['nilai_uts']
        nilai_uas = request.form['nilai_uas']
        deskripsi = request.form['deskripsi']
        semester = request.form['semester']
        tahun_ajaran = request.form['tahun_ajaran']

        cursor2 = conn.cursor()
        cursor2.execute("""
            INSERT INTO nilai_novri
            (id_nilai, nis, id_mapel, nilai_tugas, nilai_uts, nilai_uas, deskripsi, semester, tahun_ajaran)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            id_nilai,
            nis,
            id_mapel,
            nilai_tugas,
            nilai_uts,
            nilai_uas,
            deskripsi,
            semester,
            tahun_ajaran
        ))

        conn.commit()
        cursor2.close()
        cursor.close()
        conn.close()
        return redirect(url_for('index'))

    cursor.close()
    conn.close()
    return render_template('Tambah.html', siswa=siswa, mapel=mapel)

@app.route('/edit/<id_nilai>')
def edit(id_nilai):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT * FROM nilai_novri
        WHERE id_nilai = %s
    """, (id_nilai,))

    siswa_edit = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template('update.html', siswa_edit=siswa_edit)


@app.route('/update', methods=['POST'])
def update():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE nilai_novri SET
            nilai_tugas=%s,
            nilai_uts=%s,
            nilai_uas=%s,
            deskripsi=%s,
            semester=%s,
            tahun_ajaran=%s
        WHERE id_nilai=%s
    """, (
        request.form['nilai_tugas'],
        request.form['nilai_uts'],
        request.form['nilai_uas'],
        request.form['deskripsi'],
        request.form['semester'],
        request.form['tahun_ajaran'],
        request.form['id_nilai']
    ))

    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('index'))



@app.route('/Hapus/<id_nilai>')
def Hapus(id_nilai):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM nilai_novri WHERE id_nilai=%s", (id_nilai,))
    conn.commit()
    cursor.close()
    conn.close()
    flash("Data berhasil dihapus")
    return redirect(url_for('index'))

class PDF(FPDF):
    def __init__(self):
        super().__init__()
        self.add_font('DejaVu', '', 'fonts/DejaVuSans.ttf', uni=True)

    def header(self):
        self.set_font('DejaVu', '', 12)
        self.cell(0, 10, 'LAPORAN RAPOT SISWA', align='C')
        self.ln(10)

    def footer(self):
        self.set_y(-15)
        self.set_font('DejaVu', '', 9)
        self.cell(0, 10, f'Halaman {self.page_no()}', align='C')

@app.route('/cetak/<nis>')
def cetak_rapor(nis):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT s.nis, s.nama, k.nama_kelas
        FROM siswa_novri s
        JOIN kelas_novri k ON s.id_kelas = k.id_kelas
        WHERE s.nis = %s
    """, (nis,))
    siswa = cursor.fetchone()

    cursor.execute("""
         SELECT n.nis,
                m.nama_mapel,
                n.nilai_tugas,
                n.nilai_uts,
                n.nilai_uas,
                ROUND((n.nilai_tugas + n.nilai_uts + n.nilai_uas)/3, 2) AS nilai_akhir,
                n.deskripsi,
                n.semester,
                n.tahun_ajaran
        FROM nilai_novri n
        JOIN mapel_novri m ON n.id_mapel = m.id_mapel
        WHERE n.nis = %s
    """, (nis,))
    nilai = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('cetak_rapot.html', siswa=siswa, nilai=nilai)        

@app.route('/cetak_pdf/<nis>')
def cetak_pdf_siswa(nis):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT b.nis, b.nama, c.nama_mapel,
               a.nilai_tugas, a.nilai_uts, a.nilai_uas,
               ROUND((a.nilai_tugas + a.nilai_uts + a.nilai_uas)/3,2) AS nilai_akhir,
               a.deskripsi, a.semester, a.tahun_ajaran
        FROM nilai_novri a
        JOIN siswa_novri b ON a.nis = b.nis
        JOIN mapel_novri c ON a.id_mapel = c.id_mapel
        WHERE b.nis = %s
    """, (nis,))

    data = cursor.fetchall()
    cursor.close()
    conn.close()

    if not data:
        return "Data siswa tidak ditemukan"

    pdf = PDF()
    pdf.add_page()
    pdf.add_font('DejaVu','', 'fonts/DejaVuSans.ttf', uni=True)
    pdf.set_font('DejaVu','',11)

    pdf.cell(0, 8, f"NIS          : {data[0]['nis']}", ln=True)
    pdf.cell(0, 8, f"Nama         : {data[0]['nama']}", ln=True)
    pdf.cell(0, 8, f"Semester     : {data[0]['semester']}", ln=True)
    pdf.cell(0, 8, f"Tahun Ajaran : {data[0]['tahun_ajaran']}", ln=True)
    pdf.ln(5)

    pdf.cell(50,8,"Mata Pelajaran",1)
    pdf.cell(20,8,"Tugas",1)
    pdf.cell(20,8,"UTS",1)
    pdf.cell(20,8,"UAS",1)
    pdf.cell(25,8,"Akhir",1)
    pdf.cell(55,8,"Deskripsi",1)
    pdf.ln()

    for d in data:
        pdf.cell(50,8,d['nama_mapel'],1)
        pdf.cell(20,8,str(d['nilai_tugas']),1)
        pdf.cell(20,8,str(d['nilai_uts']),1)
        pdf.cell(20,8,str(d['nilai_uas']),1)
        pdf.cell(25,8,str(d['nilai_akhir']),1)
        pdf.cell(55,8,d['deskripsi'],1)
        pdf.ln()

    file_name = f"Rapot_{data[0]['nis']}_{data[0]['nama']}.pdf"
    pdf.output(file_name)

    return send_file(file_name, as_attachment=True)


if __name__ == '__main__':
    app.run(debug=True)
