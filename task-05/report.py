import csv
from math import log
from pathlib import Path
from statistics import linear_regression

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)


def decimal(value, digits):
    return f"{value:.{digits}f}".replace(".", ",")


def footer(canvas, doc):
    canvas.setFont("DejaVu", 9)
    canvas.setFillColor(colors.HexColor("#49535c"))
    canvas.drawRightString(A4[0] - doc.rightMargin, 29, str(doc.page))


def main():
    font_dir = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    pdfmetrics.registerFont(TTFont("DejaVu", str(font_dir / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVuBold", str(font_dir / "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVuBold")

    with Path("data/errors.csv").open(newline="", encoding="utf-8") as file:
        errors = list(csv.DictReader(file))
    with Path("data/profiles.csv").open(newline="", encoding="utf-8") as file:
        profiles = list(csv.DictReader(file))
    h = [float(row["h"]) for row in errors]
    e_phi = [float(row["error_phi"]) for row in errors]
    e_u = [float(row["error_u"]) for row in errors]
    log_h = [log(step) for step in h]
    p_phi = linear_regression(log_h, [log(e) for e in e_phi]).slope
    p_u = linear_regression(log_h, [log(e) for e in e_u]).slope
    profile_n = int(profiles[0]["N"])
    max_u = max(profiles, key=lambda row: abs(float(row["u_num"]) - float(row["u_exact"])))

    table_rows = [["N", "h", "EΦ", "EU", "pΦ", "pU"]]
    for i, row in enumerate(errors):
        if i == 0:
            local_phi = local_u = "–"
        else:
            log_ratio = log(h[i - 1] / h[i])
            local_phi = decimal(log(e_phi[i - 1] / e_phi[i]) / log_ratio, 3)
            local_u = decimal(log(e_u[i - 1] / e_u[i]) / log_ratio, 3)
        table_rows.append([
            row["N"], decimal(h[i], 6), decimal(e_phi[i], 6), decimal(e_u[i], 6),
            local_phi, local_u,
        ])

    body = ParagraphStyle("Body", fontName="DejaVu", fontSize=10.4,
                          leading=15, spaceAfter=6)
    title = ParagraphStyle("Title", parent=body, fontName="DejaVuBold",
                           fontSize=19, leading=24, spaceAfter=12)
    heading = ParagraphStyle("Heading", parent=body, fontName="DejaVuBold",
                             fontSize=12, leading=16, spaceBefore=8, spaceAfter=5)
    equation = ParagraphStyle("Equation", parent=body, alignment=TA_CENTER)
    caption = ParagraphStyle("Caption", parent=equation, fontSize=9.5, leading=13,
                             spaceBefore=5)
    small = ParagraphStyle("Small", parent=body, fontSize=8.5, leading=12,
                           textColor=colors.HexColor("#49535c"), spaceBefore=7)

    table = Table(table_rows, colWidths=[55, 84, 84, 84, 68, 68])
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "DejaVu"),
        ("FONTNAME", (0, 0), (-1, 0), "DejaVuBold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#edf1f4")),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.HexColor("#a9b5bf")),
        ("LINEBELOW", (0, -1), (-1, -1), 0.6, colors.HexColor("#a9b5bf")),
    ]))

    story = [
        Paragraph("Краевая задача для потенциала течения", title),
        Paragraph("Постановка задачи", heading),
        Paragraph("Рассматриваем стационарное радиальное течение невязкой жидкости "
                  "с распределёнными источниками. Ищем безразмерный потенциал Φ "
                  "и радиальную скорость U = Φ′.", body),
        Paragraph("Φ″ + Φ′/R = 9R, &nbsp; 1 ≤ R ≤ 4,"
                  "&nbsp;&nbsp; Φ(1) = 1, &nbsp; Φ(4) = 64 − 24 ln 4.", equation),
        Paragraph("Для проверки используем точные решения из условия.", body),
        Paragraph("Φ<sub>точн</sub>(R) = R³ − 24 ln R, &nbsp;&nbsp;"
                  "U<sub>точн</sub>(R) = 3R² − 24/R.", equation),
        Paragraph("Выбор метода", heading),
        Paragraph("Уравнение линейное, второго порядка, коэффициент 1/R гладок на [1, 4], "
                  "а на обоих концах заданы значения потенциала. "
                  "На равномерной сетке задаём эти значения напрямую и заменяем производные "
                  "во внутренних узлах центральными разностями второго порядка. "
                  "Каждое внутреннее уравнение связывает три соседних узла, поэтому трёхдиагональную "
                  "систему решаем прогонкой за O(N) операций. "
                  "Скорость восстанавливаем из найденного потенциала разностями "
                  "того же порядка точности, в том числе у границ.", body),
        Paragraph("Сравнение методов для этой задачи", heading),
        Paragraph("<b>Конечные разности.</b> Во всех внутренних узлах используем одну формулу. "
                  "При изменении N пересчитываются шаг и коэффициенты трёх диагоналей. "
                  "При вычислении U = Φ′ на концах нужны односторонние формулы, "
                  "поскольку соседние узлы там расположены только с одной стороны.", body),
        Paragraph("<b>Метод стрельбы.</b> Решаем задачу Коши для системы Φ′ = U, "
                  "U′ = 9R − U/R с условиями Φ(1) = 1 и U(1) = s. Наклон s выбираем "
                  "по правому граничному условию. Точная зависимость на правом конце "
                  "имеет вид Φ(4) = 64 + (s − 3) ln 4. При интегрировании по Рунге–Кутте "
                  "с фиксированным шагом зависимость от s остаётся аффинной, поэтому "
                  "нужный наклон можно найти по двум пробным расчётам. "
                  "Скорость получается сразу вместе с потенциалом.", body),
        Paragraph("<b>Метод Галеркина с конечными элементами.</b> Уравнение "
                  "(RΦ′)′ = 9R² переводим в слабую форму интегрированием по частям. "
                  "С линейными элементами матрица здесь тоже трёхдиагональна. "
                  "Нужно дополнительно собрать коэффициенты по элементам. "
                  "Производная линейного приближения постоянна на каждом элементе, "
                  "поэтому для гладкого профиля скорости пригодятся восстановление "
                  "производной или элементы более высокого порядка.", body),
        Paragraph("<b>Метод коллокаций.</b> Например, аппроксимируем потенциал одним "
                  "полиномом. Его коэффициенты определяем из двух граничных условий "
                  "и выполнения уравнения в выбранных внутренних узлах. Скорость получаем "
                  "дифференцированием полинома. На гладком решении удачный выбор базиса "
                  "и узлов, например чебышёвских, позволяет достичь высокой точности. "
                  "Для глобального полинома система обычно плотная.", body),
        PageBreak(),
        Paragraph("Разностная схема и численное решение", title),
        Paragraph("R<sub>i</sub> = 1 + ih, &nbsp; h = 3/(N − 1), &nbsp;"
                  "i = 0, …, N − 1. Здесь N — число узлов с учётом концов.", body),
        Paragraph("Во внутренних узлах заменяем производные центральными разностями.", body),
        Paragraph("Φ′(R<sub>i</sub>) ≈ (Φ<sub>i+1</sub> − Φ<sub>i−1</sub>)/(2h),", equation),
        Paragraph("Φ″(R<sub>i</sub>) ≈ (Φ<sub>i−1</sub> − 2Φ<sub>i</sub> + Φ<sub>i+1</sub>)/h².", equation),
        Paragraph("После подстановки в уравнение и умножения на h² получаем строку системы.", body),
        Paragraph("(1 − h/(2R<sub>i</sub>)) Φ<sub>i−1</sub> − 2Φ<sub>i</sub> + "
                  "(1 + h/(2R<sub>i</sub>)) Φ<sub>i+1</sub> = 9R<sub>i</sub>h².", equation),
        Paragraph("Первую и последнюю строки задают условия Φ<sub>0</sub> = 1 "
                  "и Φ<sub>N−1</sub> = 64 − 24 ln 4. На прямом ходе прогонки исключаем "
                  "нижнюю диагональ, а на обратном восстанавливаем Φ от правой границы к левой.", body),
        Paragraph("Для скорости внутри сетки используем центральную разность "
                  "U<sub>i</sub> = (Φ<sub>i+1</sub> − Φ<sub>i−1</sub>)/(2h). "
                  "На концах берём односторонние разности с тремя узлами.", body),
        Paragraph("U<sub>0</sub> = (−3Φ<sub>0</sub> + 4Φ<sub>1</sub> − Φ<sub>2</sub>)/(2h),", equation),
        Paragraph("U<sub>N−1</sub> = (3Φ<sub>N−1</sub> − 4Φ<sub>N−2</sub> + Φ<sub>N−3</sub>)/(2h).", equation),
        Paragraph("Профили потенциала и скорости", heading),
        Image("figures/profiles.png", width=475, height=202),
        Paragraph(f"Рис. 1. Численное и точное решения при N = {profile_n}.", caption),
        Paragraph("По точному решению скорость отрицательна при R &lt; 2 и положительна при "
                  "R &gt; 2, поэтому потенциал убывает до R = 2 и затем возрастает. "
                  "На рис. 1 оба профиля показаны в масштабе самих величин. "
                  "Разницу между численным и точным решениями оцениваем по таблице ошибок.", body),
        PageBreak(),
        Paragraph("Погрешности и порядок сходимости", title),
        Paragraph("Для каждой сетки вычисляем максимальные абсолютные погрешности "
                  "потенциала E<sub>Φ</sub> и скорости E<sub>U</sub> по всем узлам, "
                  "включая граничные. В таблице p — оценка по двум соседним сеткам, "
                  "p = ln(E<sub>пред</sub>/E)/ln(h<sub>пред</sub>/h).", body),
        table,
        Spacer(1, 10),
        Image("figures/convergence.png", width=388, height=210),
        Paragraph("Рис. 2. Зависимость погрешностей от шага в логарифмических координатах.", caption),
        Paragraph("Анализ результатов", heading),
        Paragraph(f"По наклону прямой, построенной методом наименьших квадратов по всем "
                  f"точкам (ln h, ln E), получаем p<sub>Φ</sub> = {decimal(p_phi, 3)} "
                  f"и p<sub>U</sub> = {decimal(p_u, 3)}. На двух самых мелких сетках "
                  f"оценки равны {local_phi} и {local_u} соответственно. "
                  "Теоретический ориентир для обеих величин — второй порядок.", body),
        Paragraph(f"При N = {profile_n} наибольшая ошибка скорости достигается при "
                  f"R = {decimal(float(max_u['R']), 3)} и равна "
                  f"{decimal(abs(float(max_u['u_num']) - float(max_u['u_exact'])), 6)}. "
                  "Поэтому для скорости важно учитывать точность разностной формулы "
                  "у границы. На грубых сетках в ошибку этой формулы заметный вклад "
                  "могут вносить члены выше второго порядка.", body),
        Paragraph("Вывод", heading),
        Paragraph(f"Оценка порядка для потенциала по всей серии сеток равна "
                  f"{decimal(p_phi, 3)}. Для скорости на двух самых мелких сетках "
                  f"получили порядок {local_u}, а при N = {errors[-1]['N']} "
                  f"максимальная погрешность скорости составила {decimal(e_u[-1], 6)}.", body),
        Paragraph("Материалы курса. ДЗ к занятию 5, занятие 5 (§16–18, §37), занятие 3 (§3).", small),
    ]

    doc = SimpleDocTemplate(
        "report.pdf", pagesize=A4, leftMargin=49, rightMargin=49,
        topMargin=46, bottomMargin=48, title="ДЗ №5. Краевая задача для потенциала течения",
    )
    doc.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    main()
