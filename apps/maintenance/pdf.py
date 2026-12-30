from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
from apps.core.context import ADDRESS
from .services import totals,label
def make_statement(user,rows,start,end,info):
    stream=BytesIO();doc=SimpleDocTemplate(stream,pagesize=A4,rightMargin=40,leftMargin=40,topMargin=38,bottomMargin=40)
    navy=colors.HexColor("#122b50"); pale=colors.HexColor("#eef3fa")
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Banner",fontName="Helvetica-Bold",fontSize=21,leading=26,textColor=navy))
    styles.add(ParagraphStyle(name="SmallMuted",fontSize=9,leading=13,textColor=colors.HexColor("#53647a")))
    def p(s,style="Normal"):return Paragraph(escape(str(s)),styles[style])
    story=[p(info.get("name","Balaji Blossom Apartment"),"Banner"),p(info.get("address",ADDRESS),"SmallMuted"),Spacer(1,16),p("Maintenance statement","Heading2"),p(f"{user['name']} | Wing {user['wing']} | Flat {user['flat_no']}"),p(f"{label(*start)} – {label(*end)}","SmallMuted"),Spacer(1,14)]
    s=totals(rows)
    cards=Table([["Verified (INR)","Pending (INR)","Outstanding (INR)"],[f"{s['verified']:,}",f"{s['pending']:,}",f"{s['outstanding']:,}"]],colWidths=[171.5]*3)
    cards.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),pale),("FONTNAME",(0,1),(-1,1),"Helvetica-Bold"),("FONTSIZE",(0,1),(-1,1),16),("TEXTCOLOR",(0,0),(-1,-1),navy),("BOTTOMPADDING",(0,0),(-1,-1),8),("TOPPADDING",(0,0),(-1,-1),7)]))
    story.extend([cards,Spacer(1,18)])
    data=[["Maintenance period","Payment date","Amount (INR)","Status","Due (INR)"]]
    for r in rows:data.append([r["period"],r.get("payment_date") or "—",str(r["amount"]),r["status"].replace("_"," ").title(),str(r["outstanding"])])
    table=Table(data,colWidths=[130,100,95,100,89],repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),navy),("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),9),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,pale]),("BOTTOMPADDING",(0,0),(-1,-1),9),("TOPPADDING",(0,0),(-1,-1),9),("ALIGN",(2,1),(2,-1),"RIGHT"),("ALIGN",(4,1),(4,-1),"RIGHT")]))
    story+=[table,Spacer(1,14),p("Outstanding includes unpaid, pending and rejected applicable dues. A payment is credited only after verification.","SmallMuted")]
    def footer(canvas,doc):
        canvas.setFont("Helvetica",8);canvas.setFillColor(navy);canvas.drawString(40,22,"Balaji Blossom • Maintenance records");canvas.drawRightString(A4[0]-40,22,f"Page {doc.page}")
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return stream.getvalue()
