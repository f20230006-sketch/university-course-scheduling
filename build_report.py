"""Build PDF report from editable Markdown and actual generated results (reportlab)."""
import csv
import json
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

ROOT = Path(__file__).parent
styles = getSampleStyleSheet()
styles['BodyText'].fontSize = 10
styles['BodyText'].leading = 14
story = []
for line in (ROOT / 'REPORT.md').read_text(encoding='utf-8').splitlines():
    if not line.strip():
        continue
    style = 'Title' if line.startswith('# ') else 'Heading2' if line.startswith('## ') else 'BodyText'
    story.append(Paragraph(escape(line.lstrip('# ')), styles[style]))
    story.append(Spacer(1, 6))

story.append(Paragraph('Appendix A - Generated results', styles['Heading2']))
results = json.loads((ROOT / 'results/results.json').read_text())
rows = [['Scenario', 'Status', 'Penalty', 'Nodes', 'Seconds']]
for name, r in results.items():
    rows.append([name.replace('_', ' '), r['status'], str(r['objective']), str(r['nodes']), f"{r['seconds']:.6f}"])


def add_table(rows):
    cells = [[Paragraph(escape(str(v)), styles['BodyText']) for v in row] for row in rows]
    table = Table(cells, repeatRows=1, hAlign='LEFT')
    table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dce8f5')),
                               ('GRID', (0, 0), (-1, -1), .4, colors.lightgrey),
                               ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                               ('BOTTOMPADDING', (0, 0), (-1, -1), 8)]))
    story.append(table)
    story.append(Spacer(1, 14))


add_table(rows)
story.append(Paragraph('Appendix B - Optimal timetable', styles['Heading2']))
with (ROOT / 'results/optimized.csv').open() as f:
    add_table(list(csv.reader(f)))


def footer(canvas, doc):
    canvas.setFont('Helvetica', 8)
    canvas.drawString(inch, .5 * inch, 'MATH F212 | University Course Scheduling | Synthetic demonstration data')
    canvas.drawRightString(7.25 * inch, .5 * inch, str(doc.page))


out = ROOT / 'output/pdf/project-report.pdf'
out.parent.mkdir(parents=True, exist_ok=True)
SimpleDocTemplate(str(out), rightMargin=inch, leftMargin=inch,
                  topMargin=.65 * inch, bottomMargin=.8 * inch).build(story, onFirstPage=footer, onLaterPages=footer)
print(out)
