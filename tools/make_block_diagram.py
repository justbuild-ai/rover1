# Generates docs/images/ROVER1-System-Block-Diagram.svg (run: python3 tools/make_block_diagram.py). Edit here, not the SVG.
W,H=1280,780
INK="#1b1f24"; DIM="#5b636e"; RULE="#9aa1ab"; GROUP="#f3f4f6"; POWER="#b7bcc4"; SAFE="#1b1f24"
out=[]
def t(x,y,s,size=14,weight=400,color=INK,anchor="start"):
    s=s.replace("&","&amp;").replace("<","&lt;")
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{s}</text>')
def group(x,y,w,h,label):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{GROUP}"/>')
    t(x+18,y+28,label,15,700,DIM)
def block(x,y,w,h,title,lines=(),kind="plain"):
    sw={"plain":1.4,"safe":3.2,"adv":1.6}[kind]
    dash=' stroke-dasharray="7 5"' if kind=="adv" else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="#fff" stroke="{INK}" stroke-width="{sw}"{dash}/>')
    t(x+14,y+25,title,15,700)
    for i,l in enumerate(lines): t(x+14,y+47+i*19,l,13,400,DIM)
def line(pts,kind="data",arrow="end"):
    d="M"+" L".join(f"{a},{b}" for a,b in pts)
    st={"data":f'stroke="{INK}" stroke-width="1.6"',"wireless":f'stroke="{INK}" stroke-width="1.6" stroke-dasharray="6 5"',
        "power":f'stroke="{POWER}" stroke-width="6"',"dev":f'stroke="{RULE}" stroke-width="1.6" stroke-dasharray="3 4"'}[kind]
    m=""
    if kind!="power":
        if arrow in("end","both"): m+=' marker-end="url(#ah)"'
        if arrow=="both": m+=' marker-start="url(#ahs)"'
    out.append(f'<path d="{d}" fill="none" {st}{m}/>')
def label(x,y,s,anchor="middle",size=12.5,color=INK,weight=600):
    w=len(s)*size*0.56+10
    x0={"middle":x-w/2,"start":x-5,"end":x-w+5}[anchor]
    out.append(f'<rect x="{x0}" y="{y-14}" width="{w}" height="19" rx="4" fill="#fff"/>')
    t(x,y,s,size,weight,color,anchor)

t(40,44,"ROVER1 system block diagram",24,800)
t(40,68,"Interface IDs (IF-…) are defined in docs/ROVER1-EICD.md. Thick border: deterministic safety, always in the loop.",13.5,400,DIM)

# groups
group(30,90,600,560,"On the rover")
group(660,90,300,250,"Operator")
group(660,380,590,270,"Home network (reference set-up)")

# rover blocks
block(60,135,190,62,"Battery",["2S Li-ion, 7.4 V, 4000 mAh"])
block(60,245,190,62,"Smart Car Shield V3.0",["Connectors, power switch"])
block(290,215,310,150,"UNO R3 (ATmega328P, 16 MHz)",["Body (rover firmware)","Forward refusal under 15 cm","Link-loss stop after 3 s","Hardware watchdog: motors off in 1 s"],"safe")
block(420,125,180,62,"BT16 module",["Bluetooth LE, UART 9600"])
block(60,420,190,62,"L298N motor driver",["Two H-bridges, PWM"])
block(60,545,190,62,"4 DC gear motors",["Paired per side (skid steer)"])
block(290,420,170,80,"Distance sensor",["HC-SR04 ultrasonic","on SG90 servo (sweep)"])
block(480,420,120,80,"Line tracker",["3 downward","IR sensors"])

block(290,525,310,105,"Camera phone (optional)",["Eye: old Android phone, camera page","Own battery, no wiring to the rover","Sees and advises, never drives"],"adv")
line([(600,585),(680,585)],"wireless","end")
label(645,572,"IF-C",size=12)

# rover links
line([(155,197),(155,245)],"power")
line([(250,276),(290,276)],"power"); line([(120,307),(120,420)],"power")
label(186,227,"IF-P power",size=12)
line([(370,365),(370,395),(155,395),(155,420)],"data")
label(262,400,"IF-S PWM + direction",size=12)
line([(155,482),(155,545)],"data")
line([(375,365),(375,420)],"data")
line([(540,420),(540,365)],"data")
label(548,395,"IF-S",size=12,anchor="start")
line([(510,187),(510,215)],"data","both")
label(545,206,"UART",size=12,anchor="start")

# laptop (dev only)
block(290,690,310,62,"Laptop (development only)",["USB: firmware upload, test scripts"],"plain")
line([(600,330),(615,330),(615,721),(600,721)],"dev","both")
label(615,672,"USB, IF-L",size=12)

# operator
block(680,135,260,180,"Android phone, Chrome",["Console (control web page)","Sim, Cam and Radar views","Telemetry, data log","Plan (open loop), Goal (closed loop)","STOP always available"])
line([(600,150),(680,150)],"wireless","both")
label(640,140,"IF-B",size=12)
t(640,172,"BLE",11.5,600,INK,"middle"); t(640,187,"~10 m",11.5,400,DIM,"middle")
t(640,207,"carries",11.5,400,DIM,"middle"); t(640,222,"IF-L",11.5,400,DIM,"middle")

# home network
block(680,430,260,170,"Raspberry Pi 5 (16 GB)",["Brain: serves the page","Guard: command whitelist,","value clamps, forward","block under 25 cm,","camera veto (stop only)"],"safe")
block(970,430,260,170,"Mac mini (M4, 24 GB)",["Ollama, Gemma 8B: plans,","next step, picture reading","Object detector (YOLO)","Advisory only, untrusted"],"adv")
line([(922,315),(922,430)],"wireless","both")
label(915,360,"IF-H  HTTP over Wi-Fi",size=12,anchor="end")
line([(940,515),(970,515)],"data","both")
label(955,500,"IF-M",size=12)
label(955,545,"IF-V",size=12)
line([(940,560),(970,560)],"data","both")

# legend
lx,ly=985,135
t(lx,ly-12,"Legend",14,700,DIM)
out.append(f'<rect x="{lx}" y="{ly}" width="36" height="22" rx="5" fill="#fff" stroke="{INK}" stroke-width="3.2"/>'); t(lx+48,ly+16,"Deterministic safety",13)
out.append(f'<rect x="{lx}" y="{ly+34}" width="36" height="22" rx="5" fill="#fff" stroke="{INK}" stroke-width="1.6" stroke-dasharray="7 5"/>'); t(lx+48,ly+50,"Advisory only (AI model)",13)
out.append(f'<rect x="{lx}" y="{ly+68}" width="36" height="22" rx="5" fill="#fff" stroke="{INK}" stroke-width="1.4"/>'); t(lx+48,ly+84,"Hardware or service",13)
line([(lx,ly+115),(lx+36,ly+115)],"data"); t(lx+48,ly+120,"Wired data",13)
line([(lx,ly+140),(lx+36,ly+140)],"wireless"); t(lx+48,ly+145,"Wireless data",13)
line([(lx,ly+165),(lx+36,ly+165)],"power"); t(lx+48,ly+170,"Power",13)
line([(lx,ly+190),(lx+36,ly+190)],"dev","none"); t(lx+48,ly+195,"Development link",13)

svg=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica Neue, Helvetica, Arial, sans-serif">
<title>ROVER1 system block diagram</title>
<defs>
<marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>
<marker id="ahs" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M10,0 L0,5 L10,10 z" fill="{INK}"/></marker>
</defs>
<rect width="{W}" height="{H}" fill="#ffffff"/>
{chr(10).join(out)}
</svg>'''
open(__import__("pathlib").Path(__file__).resolve().parent.parent / "docs/images/ROVER1-System-Block-Diagram.svg","w").write(svg)
