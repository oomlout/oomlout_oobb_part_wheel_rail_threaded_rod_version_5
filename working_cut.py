"""Single-source cut schedule and dimensioned drawing sheets for the rail kit."""
from pathlib import Path
import csv
import json
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from presentation.scripts.lib.assembly_book_sheets import sheet_fonts, sheet_header


def schedule(folder, kit):
    layout = kit["oobb_details"]
    parts = folder.parent
    rail = json.loads((parts / layout["components"]["rail"] / "rail_manifest.json").read_bytes())["printable"]
    corner = json.loads((parts / layout["components"]["corner"] / "corner_manifest.json").read_bytes())["printable"]
    rows = []
    overrun = kit["guide"]["end_allowance_mm"]
    for stock in kit["stock"]:
        name = stock["run"]
        count = sum(row["role"].startswith(name+"_") for row in layout["printed_pieces"])
        span = rail["length_mm"] * count
        reach = stock["length_mm"] - span - overrun
        if (stock["quantity"] != 2 or stock["length_mm"] >= stock["stock_mm"]
                or not corner["nut_front"] + corner["nut_depth"] <= reach < corner["socket_depth_inner"]):
            raise ValueError(f"Check the stock length and captive nut engagement for {name}")
        for number in range(1, stock["quantity"]+1):
            rows.append(dict(piece=stock["label"]+str(number), run=name, quantity=1,
                             material=stock["material"], diameter_mm=6, stock_mm=stock["stock_mm"],
                             finished_length_mm=stock["length_mm"], sections=count, assembled_run_mm=span,
                             end_allowance_mm=overrun, insertion_mm=reach, datum="original square end",
                             preparation="Square cut on waste side, deburr both ends, check M6 thread. No holes.",
                             stock_id=stock["hardware"]))
    if [row["piece"] for row in rows] != ["A1", "A2", "B1", "B2"]:
        raise ValueError("Expected two approach and two exit rods")
    return rows


def draw(pdf, data, page):
    bold, regular, mono, _ = sheet_fonts()
    rows = data["cut"]
    listing = page["kind"] == "cut_list"
    if listing:
        title = "Cut list"
    else:
        i = 2 * (page["number"]-1)
        row, other = rows[i:i+2]
        title = f"{row['run'].title()} rods   /   {row['piece']} and {other['piece']}"
    left, right, top, bottom = sheet_header(pdf, data, title)

    def label(x, y, text, size=11, face=regular):
        pdf.setFont(face, size)
        pdf.drawString(x, y, text)

    if listing:
        label(left, top-23, "M6 threaded steel rod    /    Four finished pieces    /    Dimensions in millimetres", 14, bold)
        columns = [0, 68, 185, 311, 438, 560, 656]
        values = ["ID", "Run", "Stock", "Finish", "Sections", "Run length", "Insertion"]
        for x, header in zip(columns, values):
            label(left+x, top-69, header, 11, bold)
        for i, row in enumerate(rows):
            y = top-105-i*37
            pdf.line(left, y+22, right, y+22)
            for x, value in zip(columns, ("piece","run","stock_mm","finished_length_mm","sections","assembled_run_mm","insertion_mm")):
                label(left+x, y, str(row[value]), 12, mono)
        pdf.line(left, top-232, right, top-232)
        label(left, top-273, "Before assembly", 16, bold)
        lines = (
            "Use one length of stock per row. A1 and A2 run through five rails each. B1 and B2 run through three.",
            "Measure from an intact square end. Put the blade on the waste side of the finish mark to allow for the kerf.",
            "Deburr the ends and check that an M6 nut threads over the cut. No drilling or tapping is required.",
            f"Leave {rows[0]['end_allowance_mm']:g} mm at the outer end for the retaining nut. The remaining length engages the corner nut.",
            "The following sheets show one rod of each pair. Use the written dimensions and check the scale before measuring.")
        for i, line in enumerate(lines):
            label(left, top-304-24*i, line)
        return

    stock, length = row["stock_mm"], row["finished_length_mm"]
    scale = 4 if stock > 500 else 2
    label(left, top-25, f"2 × M6 threaded steel rod    /    {stock} mm stock    /    {length} mm finished", 15, bold)
    label(left, top-52, f"Length scale 1:{scale} on landscape A4 at 100%. Diameter exaggerated. The drawing applies to both rods.")
    x0 = (left+right-stock*mm/scale)/2
    x1, end = x0+length*mm/scale, x0+stock*mm/scale
    y = top-183

    def dimension(a, b, yy, text):
        pdf.setLineWidth(.8)
        pdf.line(a, yy, b, yy)
        for x in (a,b):
            pdf.line(x, yy-6, x, yy+6)
            pdf.line(x-3, yy-3, x+3, yy+3)
        pdf.setFont(bold, 12)
        pdf.drawCentredString((a+b)/2, yy+6, text)
    dimension(x0, end, y+78, f"{stock} mm stock")
    dimension(x0, x1, y+37, f"{length} mm finished")
    pdf.setStrokeGray(0)
    pdf.setLineWidth(1)
    pdf.rect(x0,y-9,end-x0,18)
    with_waste = int(end-x1)
    for i in range(0, with_waste-9, 7):
        pdf.line(x1+i,y-9,x1+i+9,y+9)
    pdf.setLineWidth(2)
    pdf.line(x1,y-20,x1,y+25)
    label(x0, y-34, "Datum", 10, bold)
    label(x1-14, y-34, "Cut", 10, bold)
    pdf.setFont(regular, 10)
    pdf.drawCentredString((x1+end)/2, y+17, "Waste")
    label(left, y-78, f"Check after cutting    /    {row['piece']} and {other['piece']}", 15, bold)
    label(left, y-109, f"Measure {length} mm end to end after deburring. Check that both ends accept an M6 nut. No drilling required.")
    span, overrun, reach = row["assembled_run_mm"], row["end_allowance_mm"], row["insertion_mm"]
    body = span / row['sections']
    label(left, y-140, f"{row['sections']} × {body:g} mm straight body = {span:g} mm     +     {overrun:g} mm free end     +     {reach:g} mm into the corner", 12, bold)
    label(left, y-170, "Use the original square end as the zero point. Leave the full finished length on the datum side of the cut.")
    dimension(left, left+50*mm, y-226, "50 mm print check")
    label(left+175, y-225, "If the bar does not measure 50 mm, use the written dimensions.")


def publish(folder, data):
    rows = data["cut"]
    csv_path = folder / "cut_list.csv"
    with csv_path.open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        length = row["finished_length_mm"]
        text = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{length}mm" height="6mm" viewBox="0 0 {length} 6">
<title>{row['piece']} · M6 threaded rod · check {length} mm length · side elevation</title>
<g id="outline"><rect width="{length}" height="6" fill="none" stroke="black" stroke-width="0.1"/></g>
<g id="holes"/><g id="annotations"><text x="3" y="4" font-size="3">{row['piece']}   {length} mm</text></g>
</svg>
"""
        (folder / f"{row['piece']}.svg").write_text(text, encoding="utf8")
    pdf = Canvas(str(folder/"cutting.pdf"), pagesize=(297*mm,210*mm), invariant=1)
    pdf.setTitle("64 mm track / M6 rod cutting sheets")
    pdf.setAuthor("OOBB")
    for spec in data["book_pages"]:
        if spec["kind"] in ("cut_list","cut_sheet"):
            draw(pdf, data, spec)
            pdf.setFont(sheet_fonts()[1],8)
            pdf.drawString(35,7,"AI-generated CAD instructions. Check dimensions against the printed parts.")
            pdf.showPage()
    pdf.save()
