"""
01_rebuild_bbs2022_dataset.py

Extracts the census indicators from the BBS Population and Housing Census 2022 District Reports
(PDF) and matches the census units to the 654 GADM level-4 polygons (crosswalk rules documented in
the output). Needs the eight District Report PDFs and unit lists in Data/BBS_2022_District_Report/
(not included; public at https://bbs.gov.bd). Its outputs are included in Data/Excel_Sheets/Inputs/Census_BBS2022/.

Usage: python Analysis/Python/01_rebuild_bbs2022_dataset.py [--root <repository root>]
"""
import argparse, os, re, subprocess
import numpy as np, pandas as pd, geopandas as gpd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root

DISTRICTS = ['Bogura', 'Joypurhat', 'Naogaon', 'Natore', 'Nawabganj', 'Pabna', 'Rajshahi', 'Sirajganj']
XLS = {'Bogura': 'Bogra.xls'}  # others are <District>.xls

# ---------------------------------------------------------------- text extraction
def extract_text(pdf, cache):
    out = os.path.join(cache, os.path.basename(pdf).replace('.pdf', '.txt'))
    if not os.path.exists(out):
        subprocess.run(['pdftotext', '-layout', pdf, out], check=True)
    return open(out, encoding='utf8').read().split('\n')

def clean(l):
    return l.replace('\x0c', '').replace('\x07', ' ').replace('\t', ' ')

T01 = re.compile(r'^\s*([A-Za-z][A-Za-z0-9 .,\'()\-/]*?)\s+' + r'\s+'.join([r'(\d+)'] * 8) + r'\s*$')
ROW = re.compile(r'^\s*(Ward\s*No\.?\s*-?\s*\d+(?:\s*\([Pp]art\))?|[A-Za-z][A-Za-z .,\'()\-/]*?[A-Za-z.)])\s+(-?\d[\d.\s-]*)$')
NUM = re.compile(r'-?\d+(?:\.\d+)?')

def hdr(code):
    return re.compile(r'Table\s*' + code + r'\b')

def region(L, code):
    s = [i for i, l in enumerate(L) if i > 2000 and hdr(code).search(clean(l)) and '....' not in l][0]
    nxt = [i for i, l in enumerate(L) if i > s + 3 and re.search(r'^\W*Table\s*(P|HH|0)\s*\d', clean(l).strip())
           and not hdr(code).search(l)]
    return s, (nxt[0] if nxt else len(L))

def table01(d, L):
    """Hierarchy of all units from Table 01 (Household and Population by Type of Dwelling)."""
    s, e = region(L, '01')
    rows, up, parent, first = [], None, None, True
    for ln in range(s, e):
        m = T01.match(clean(L[ln]))
        if not m:
            continue
        name = re.sub(r'\s+', ' ', m.group(1).strip()).replace('paurashava', 'Paurashava')
        hh, pop = int(m.group(2)), int(m.group(3))
        if first:
            rows.append(dict(District=d, Level='District', Upazila='', Parent='', Name=name, HH=hh, Pop=pop, line=ln)); first = False; continue
        if name in ('Rural', 'Urban'):
            continue
        if name.endswith('Upazila') or name.endswith('Thana'):
            up, parent, lvl = name, None, 'Upazila'
        elif 'City Corporation' in name:
            parent, up, lvl = name, None, 'CityCorp'
        elif name.endswith('Paurashava') or name.endswith('Cantonment'):
            parent, lvl = name, 'Paurashava'
        elif name.startswith('Ward'):
            lvl = 'Ward'
        elif name.endswith('Union'):
            parent, lvl = None, 'Union'
        else:
            lvl = 'OTHER'
        rows.append(dict(District=d, Level=lvl, Upazila=up if lvl != 'CityCorp' else '',
                         Parent=parent if lvl == 'Ward' else '', Name=name, HH=hh, Pop=pop, line=ln))
    return rows

def nn(s):
    s = s.lower(); s = re.sub(r'\(part\)', '', s); s = s.replace('paurashava', 'pau')
    s = re.sub(r'\b(union|upazila)\b', '', s); s = re.sub(r'[^a-z0-9]', '', s)
    return re.sub(r'(.)\1+', r'\1', s)

def same(a, b):
    a, b = nn(a), nn(b)
    return a == b or (len(b) >= 3 and a.endswith(b)) or (len(a) >= 3 and b.endswith(a))

def parse_table(L, code, ref):
    """Parse a union-level table and align its rows, in order, to the Table 01 hierarchy."""
    s, e = region(L, code); out, pend = [], ''
    for l in L[s + 1:e]:
        l = clean(l); m = ROW.match(l)
        if m:
            nm = pend[:-1] + m.group(1) if pend.endswith('-') else re.sub(r'\s+', ' ', (pend + ' ' + m.group(1))).strip()
            out.append((nm, [float(x) for x in NUM.findall(m.group(2))])); pend = ''
        else:
            t = l.strip()
            if t and re.fullmatch(r'[A-Za-z][A-Za-z .()\-]*', t) and len(t) < 40 and \
               not re.match(r'(Paurashava,|Paurashava and|Location|and Location|Total|Number|Percent|Union and)', t):
                pend = (pend + t) if pend.endswith('-') else (pend + ' ' + t).strip()
            elif t:
                pend = ''
    refl = list(zip(ref.index, ref.Name)); res, j = {}, 0
    for n, v in out:
        if n in ('Rural', 'Urban'):
            continue
        for k in range(j, min(j + 6, len(refl))):
            if same(refl[k][1], n):
                res[refl[k][0]] = v; j = k + 1; break
    return res

# ---------------------------------------------------------------- GIS <-> BBS crosswalk
def norm_name(s):
    s = s.lower()
    for t in [' union', ' paurashava', ' paurashav', ' upazila', ' thana', ' sadar']:
        s = s.replace(t, '')
    s = re.sub(r'\(.*?\)', '', s); s = re.sub(r'[^a-z]', '', s)
    for a, b in [('oo', 'u'), ('ou', 'u'), ('bh', 'b'), ('dh', 'd'), ('th', 't'), ('kh', 'k'), ('gh', 'g'), ('ch', 'c'),
                 ('sh', 's'), ('ph', 'f'), ('w', 'b'), ('v', 'b'), ('y', 'i'), ('ee', 'i'), ('o', 'a'), ('j', 'z')]:
        s = s.replace(a, b)
    return re.sub(r'(.)\1', r'\1', s)

# (District, GIS Upazila, GIS Union) -> [(BBS upazila prefix, BBS unit name)]
# Single entries = spelling differences. Multiple entries = a BBS 2022 unit that has no polygon of its own
# in the GADM layer and is absorbed by the polygon it was carved out of (see README for evidence).
MANUAL = {
 ('Bogura','Adamdighi','Champapur'):[('Adamdighi','Chanpapur Union')],
 ('Bogura','Bogra Sadar','Bogra Paurashava'):[('Bogura Sadar','Bogura Paurashava')],
 ('Bogura','Bogra Sadar','Fapore'):[('Bogura Sadar','Fanpore Union')],
 ('Bogura','Bogra Sadar','Sekherkola'):[('Bogura Sadar','Sheikherkola Union')],
 ('Bogura','Dhunat','Chaukibari'):[('Dhunat','Choukibari Union')],
 ('Bogura','Dhunat','Gosainbari'):[('Dhunat','Gosaibari Union')],
 ('Bogura','Dhupchanchia','Dhupchanchia'):[('Dupchachia','Dupchachia Union')],
 ('Bogura','Dhupchanchia','Dhupchanchia Paurashava'):[('Dupchachia','Dupchachia Paurashava')],
 ('Bogura','Dhupchanchia','Talora'):[('Dupchachia','Talora Union'),('Dupchachia','Talora Paurashava')],
 ('Bogura','Gabtali','Dakshinpara Union'):[('Gabtali','Dakkhinpara Union')],
 ('Bogura','Gabtali','Nepaltali'):[('Gabtali','Nepaltali Union'),('Gabtali','Sukhanpukur Union')],
 ('Bogura','Kahaloo','Jamgaon'):[('Kahaloo','Jamgram Union')],
 ('Bogura','Kahaloo','Kalai Majh Para'):[('Kahaloo','Kalai Union')],
 ('Bogura','Kahaloo','Urail'):[('Kahaloo','Murail Union')],
 ('Bogura','Nandigram','Thalta Majhgram'):[('Nandigram','Thalta Majgram Union')],
 ('Bogura','Shajahanpur','Majhira'):[('Shajahanpur','Majhira Union'),('Shajahanpur','Bogura Cantonment Union')],
 ('Bogura','Sherpur','Shah- Bandegi'):[('Sherpur','Shahbandagi Union')],
 ('Bogura','Shibganj','Saidpur'):[('Shibganj','Syedpur Union')],
 ('Joypurhat','Akkelpur','Rukindipur'):[('Akkelpur','Rukundipur Union')],
 ('Joypurhat','Khetlal','Batara'):[('Khetlal','Bara Tara Union')],
 ('Joypurhat','Khetlal','Khetlal'):[('Khetlal','Khetlal Paurashava'),('Khetlal','Tulsiganga Union')],
 ('Naogaon','Atrai','Bhopara'):[('Atrai','Bhonpara Union')],
 ('Naogaon','Dhamoirhat','Agra Digun'):[('Dhamoirhat','Agra Dwigun Union')],
 ('Naogaon','Dhamoirhat','Omar'):[('Dhamoirhat','Umar Union')],
 ('Naogaon','Manda','Mainani'):[('Manda','Mainam Union')],
 ('Naogaon','Naogaon Sadar','Baktiarpur'):[('Naogaon Sadar','Baktarpur Union')],
 ('Naogaon','Naogaon Sadar','Hashaighari'):[('Naogaon Sadar','Hansaigari Union')],
 ('Naogaon','Naogaon Sadar','Sekherpur'):[('Naogaon Sadar','Shikarpur Union')],
 ('Naogaon','Patnitala','Matindhar'):[('Patnitala','Matiandar Union')],
 ('Naogaon','Raninagar','Bargachha'):[('Raninagar','Baragachha Union')],
 ('Natore','Bagati Para','Fhaguradiar'):[('Bagatipara','Faguar Diar Union')],
 ('Natore','Baraigram','Chandi'):[('Baraigram','Chandai Union')],
 ('Natore','Baraigram','Majgaon'):[('Baraigram','Majhgaon Union')],
 ('Natore','Lalpur','Gopalpur (Lalpur) Paurashav'):[('Lalpur','Paurashava')],
 ('Natore','Lalpur','Kadam Chilan'):[('Lalpur','Kadim Chilan Union')],
 ('Natore','Natore Sadar','Khajuria'):[('Naldanga','Khajura Union')],
 ('Natore','Natore Sadar','Lakshmipur Kholabaria'):[('Natore Sadar','Lakkhipur Kholabaria Union')],
 ('Natore','Singra','Chaugram'):[('Singra','Chougram Union')],
 ('Natore','Singra','Sherkole'):[('Singra','Sherkol Union')],
 ('Nawabganj','Gomastapur','Bhangabaria'):[('Gomastapur','Bangabari Union')],
 ('Nawabganj','Gomastapur','Chowdala'):[('Gomastapur','Choudala Union')],
 ('Nawabganj','Nachole','Fatehpur'):[('Nachole','Fatepur Union')],
 ('Nawabganj','Nachole','Nizampur'):[('Nachole','Nezampur Union')],
 ('Nawabganj','Nawabganj Sadar','Balidanga'):[('Chapainawabganj Sadar','Baliadanga Union')],
 ('Nawabganj','Shibganj','Naya Naobhanga'):[('Shibganj','Nayalabhanga Union')],
 ('Nawabganj','Shibganj','Satrujitpur'):[('Shibganj','Satrajitpur Union')],
 ('Nawabganj','Shibganj','Shahbajpur'):[('Shibganj','Shahabajpur Union')],
 ('Pabna','Atgharia','Lakshmipur'):[('Atgharia','Lakkhipur Union')],
 ('Pabna','Atgharia','Majh Para'):[('Atgharia','Majpara Union')],
 ('Pabna','Bera','Jatsakhni'):[('Bera','Jatsakhini Union')],
 ('Pabna','Bera','Kytola'):[('Bera','Kaiitola Union')],
 ('Pabna','Bera','Masundia'):[('Bera','Mashumdia Union')],
 ('Pabna','Bera','Nutan Bharenga'):[('Bera','Natun Bharenga Union')],
 ('Pabna','Bhangura','Munotosh'):[('Bhangura','Mandatosh Union')],
 ('Pabna','Bhangura','Parbhanguria'):[('Bhangura','Par Bhangura Union')],
 ('Pabna','Chatmohar','Parshadanga'):[('Chatmohar','Parshwadanga Union')],
 ('Pabna','Ishwardi','Lakshmikundi'):[('Ishwardi','Lakkhikundi Union')],
 ('Pabna','Ishwardi','Silimpur'):[('Ishwardi','Salimpur Union')],
 ('Pabna','Pabna Sadar','Ataikola'):[('Pabna Sadar','Ataikula Union')],
 ('Pabna','Pabna Sadar','Sadullahpur'):[('Pabna Sadar','Sadullapur Union')],
 ('Pabna','Santhia','Ataikola'):[('Santhia','R- Ataikula Union')],
 ('Pabna','Santhia','Gaurigram'):[('Santhia','Gourigram Union')],
 ('Pabna','Santhia','Khatu Para'):[('Santhia','Khetupara Union')],
 ('Pabna','Sujanagar','Ahammedpur'):[('Sujanagar','Ahammadpur Union')],
 ('Pabna','Sujanagar','Sujanagar'):[('Sujanagar','Bhayna Union')],
 ('Rajshahi','Baghmara','Kachhari Kayali Para'):[('Bagmara','Kachari Koalipara Union')],
 ('Rajshahi','Baghmara','Tahirpur Paurashava'):[('Bagmara','Taherpur Paurashava')],
 ('Rajshahi','Bagha','Gargari'):[('Bagha','Gargari Union'),('Bagha','Chak Rajapur Union')],
 ('Rajshahi','Charghat','Bhaya Lakshmipur'):[('Charghat','Bhaya Lakkhipur Union')],
 ('Rajshahi','Durgapur','Dharmapur (Pananagar)'):[('Durgapur','Pananagar Union')],
 ('Rajshahi','Mohanpur','Maugachhi'):[('Mohanpur','Mougachhi Union')],
 ('Rajshahi','Paba','Damkur'):[('Paba','Damkura Union')],
 ('Rajshahi','Puthia','Jeopara'):[('Puthia','Jiupara Union')],
 ('Sirajganj','Chauhali','Omarpur'):[('Chouhali','Umarpur Union')],
 ('Sirajganj','Kamarkhanda','Jhawail'):[('Kamarkhanda','Jhaail Union')],
 ('Sirajganj','Shahjadpur','Habibulla Nagar'):[('Shahjadpur','Habibullahnagar Union')],
 ('Sirajganj','Shahjadpur','Narnia'):[('Shahjadpur','Narina Union')],
 ('Sirajganj','Shahjadpur','Rupabati'):[('Shahjadpur','Rupbati Union')],
 ('Sirajganj','Sirajganj Sadar','Shialkul'):[('Sirajganj Sadar','Shialkol Union')],
 ('Sirajganj','Ullah Para','Pancha Krushi'):[('Ullapara','Panchakroshi Union')],
 ('Sirajganj','Ullah Para','Ullah Para'):[('Ullapara','Ullapara Union')],
 ('Sirajganj','Ullah Para','Ullah Para Paurashava'):[('Ullapara','Ullapara Paurashava')],
 ('Sirajganj','Ullah Para','Durganagar'):[('Ullapara','Durganagar Union'),('Ullapara','Kayra Union')],
}
AREA_SPLIT_BOGURA = [('Bogura', 'Shajahanpur', 'Paurashava'), ('Bogura', 'Shajahanpur', 'Sultanganj (Part)')]
IND = ['HHS', 'HQ', 'DT', 'NWR', 'WU', 'LR', 'FE', 'EP']
HH_WEIGHTED = {'HHS', 'HQ', 'WU', 'EP'}

def main(project, out):
    os.makedirs(out, exist_ok=True); cache = os.path.join(out, '_text_cache'); os.makedirs(cache, exist_ok=True)
    rep = os.path.join(project, 'Data', 'BBS_2022_District_Report')
    txt = {d: extract_text(os.path.join(rep, d + '.pdf'), cache) for d in DISTRICTS}

    bbs = pd.DataFrame([r for d in DISTRICTS for r in table01(d, txt[d])])
    for d in DISTRICTS:   # internal check: upazilas sum to the district
        b = bbs[bbs.District == d]
        assert b[b.Level == 'District'].Pop.iloc[0] == b[b.Level == 'Upazila'].Pop.sum(), d
    bbs.loc[bbs.Level == 'OTHER', 'Level'] = 'Paurashava'   # Naogaon prints 'paurashava' in lower case

    # GIS units (row order = Rajshahi_UL.shp = district xls sheets concatenated)
    G = gpd.read_file(os.path.join(project, 'Data', 'GIS', 'boundaries', 'Rajshahi_UL.shp'))
    xls = []
    for d in DISTRICTS:
        v = pd.read_excel(os.path.join(rep, XLS.get(d, d + '.xls'))); v.columns = [c.upper() for c in v.columns]; v['District'] = d; xls.append(v)
    xl = pd.concat(xls, ignore_index=True)
    assert len(xl) == len(G) == 654 and (xl.UNION.str[:20].values == G.NAME_4.str[:20].values).all()
    gis = pd.DataFrame({'District': xl.District, 'Upazila': xl.UPAZILA, 'Union': xl.UNION, 'Adm_Type': xl.ADM_TYPE})
    gis['GID_4'] = G.GID_4.values
    gis.loc[gis.Union.str.startswith('Gopalpur (Lalpur) Paurashav'), 'Union'] = 'Gopalpur (Lalpur) Paurashav'
    area = G.to_crs(32646).area.values / 1e6

    B = bbs[bbs.Level.isin(['Union', 'Paurashava'])].copy(); B['n'] = B.Name.map(norm_name)
    def bid(d, up, name):
        c = B[(B.District == d) & (B.Name == name) & (B.Upazila.str.startswith(up))]
        assert len(c) == 1, (d, up, name); return c.index[0]
    alloc, used = [], set()
    for i, r in gis[gis.Adm_Type != 'Ward'].iterrows():
        k = (r.District, r.Upazila, r.Union)
        if k in MANUAL:
            for up, nm in MANUAL[k]:
                alloc.append((i, bid(r.District, up, nm), 1.0, 'manual name/parent crosswalk' if len(MANUAL[k]) == 1 else 'parent polygon absorbs new BBS unit'))
        elif k in AREA_SPLIT_BOGURA:
            continue
        else:
            c = B[(B.District == r.District) & (B.n == norm_name(r.Union)) & (B.Level == r.Adm_Type)]
            if len(c) > 1:
                c = c[c.Upazila.map(norm_name) == norm_name(r.Upazila)]
            assert len(c) == 1, ('no unique match', k)
            alloc.append((i, c.index[0], 1.0, 'exact normalised name'))
    rp, rs = [gis[(gis.District == a) & (gis.Upazila == b) & (gis.Union == c)].index[0] for a, b, c in AREA_SPLIT_BOGURA]
    bp = bid('Bogura', 'Shajahanpur', 'Bogura Paurashava')
    for rr in (rp, rs):
        alloc.append((rr, bp, area[rr] / (area[rp] + area[rs]), 'area-share split of Bogura Paurashava (Shajahanpur part)'))

    # Rajshahi City Corporation wards
    W = bbs[(bbs.District == 'Rajshahi') & (bbs.Level == 'Ward') & bbs.Upazila.fillna('').str.endswith('Thana')].copy()
    W['wno'] = W.Name.str.extract(r'(\d+)')[0].astype(int)
    gw = gis[gis.Adm_Type == 'Ward'].copy(); gw['wno'] = gw.Union.str.extract(r'(\d+)')[0].astype(int)
    for i, r in gw.iterrows():
        n, parts = r.wno, W[W.wno == r.wno]
        if n in (10, 18):
            # BBS reports ward 10 as one row and ward 18 in three thana parts; the GADM layer cuts each ward
            # into two polygons whose thana assignment does not follow the 2022 thanas, so the ward total is
            # shared between the two GIS parts by polygon area.
            sib = gw[gw.wno == n].index
            for b_ in parts.index:
                alloc.append((i, b_, area[i] / area[sib].sum(), f'ward {n} total split by area of the two GIS parts'))
        else:
            for b_ in parts.index:
                alloc.append((i, b_, 1.0, 'ward (parts summed)' if len(parts) > 1 else 'ward number'))
            if n == 1:
                alloc.append((i, W[W.wno == 2].index[0], 1.0, 'ward 2 has no GIS polygon; absorbed by GIS ward 01 (both Kashiadanga Thana)'))
    r3, r5 = gw[gw.wno == 3].index[0], gw[gw.wno == 5].index[0]
    for rr in (r3, r5):
        alloc.append((rr, W[W.wno == 4].index[0], area[rr] / (area[r3] + area[r5]), 'ward 4 has no GIS polygon; split by area between adjoining GIS wards 03 and 05'))
    AL = pd.DataFrame(alloc, columns=['row', 'bid', 'share', 'rule'])
    assert AL.row.nunique() == 654
    assert set(AL.bid) == set(B.index) | set(W.index), 'some BBS unit not allocated'
    assert np.allclose(AL.groupby('bid').share.sum(), 1)

    # indicators from the union-level tables
    need = sorted(set(AL.bid)); C = {}
    T = {}
    for code in ['01', '02', 'P08', 'P12', 'P16', 'HH 01', 'HH 06', 'HH 09', 'HH 11']:
        for d in DISTRICTS:
            ref = bbs[bbs.District == d].sort_values('line')
            T[(code, d)] = parse_table(txt[d], code, ref)
    for i in need:
        d = bbs.District[i]; g = lambda c: T[(c, d)].get(i)
        t2, p8, p12, p16, h1, h6, h9, h11 = g('02'), g('P08'), g('P12'), g('P16'), g('HH 01'), g('HH 06'), g('HH 09'), g('HH 11')
        assert g('01')[1] == bbs.Pop[i]
        C[i] = dict(HHS=h11[-1], HQ=(h1[3] + h1[4] + h1[5]) / h1[0] * 100, DT=(t2[5] + t2[7]) / t2[1] * 100,
                    NWR=p12[12] / p12[0] * 100, WU=100 - h6[1] - h6[2], LR=p8[6], FE=100 - p16[0],
                    EP=h9[-1] if h9 else np.nan)
    C = pd.DataFrame(C).T.astype(float)
    for i in C.index[C.EP.isna()]:   # Tilna Union (Naogaon) row is missing from Table HH 09: use its upazila value
        d = bbs.District[i]; up = bbs[(bbs.District == d) & (bbs.Name == bbs.Upazila[i])].index[0]
        C.loc[i, 'EP'] = T[('HH 09', d)][up][-1]
        print('EP imputed from upazila for', bbs.Name[i])

    AL['Pop'] = AL.bid.map(bbs.Pop) * AL.share; AL['HH'] = AL.bid.map(bbs.HH) * AL.share
    A2 = AL.join(C, on='bid')
    res = pd.DataFrame(index=range(654))
    res['Population'] = AL.groupby('row').Pop.sum().round().astype(int)
    res['Households_BBS'] = AL.groupby('row').HH.sum().round().astype(int)
    for k in IND:
        w = 'HH' if k in HH_WEIGHTED else 'Pop'
        res[k] = A2.groupby('row').apply(lambda x: (x[k] * x[w]).sum() / x[w].sum(), include_groups=False).round(2)
    assert res.Population.sum() == bbs[bbs.Level == 'District'].Pop.sum()

    final = gis[['GID_4', 'District', 'Upazila', 'Union', 'Adm_Type']].copy()
    final['Union'] = xl.UNION.values
    final = final.join(res)
    final['Area_km2'] = xl.AREA_KM2.round(2).values
    final['Area_geom_km2'] = area.round(4)
    final['PD'] = (final.Population / final.Area_km2).round(2)
    final = final[['GID_4', 'District', 'Upazila', 'Union', 'Adm_Type', 'Population', 'Households_BBS', 'Area_km2',
                   'Area_geom_km2', 'PD'] + IND]
    final.to_csv(os.path.join(out, 'Final_Dataset_BBS2022_Rebuilt.csv'), index=False)

    cw = AL.merge(bbs[['District', 'Upazila', 'Name', 'Level', 'Pop', 'HH', 'line']].rename(columns={
        'Upazila': 'BBS_Upazila', 'Name': 'BBS_Name', 'Level': 'BBS_Level', 'Pop': 'BBS_Pop_full', 'HH': 'BBS_HH_full', 'line': 'txt_line'}),
        left_on='bid', right_index=True)
    cw.insert(0, 'GID_4', gis.GID_4.values[cw.row]); cw.insert(1, 'GIS_Upazila', gis.Upazila.values[cw.row]); cw.insert(2, 'GIS_Union', xl.UNION.values[cw.row])
    cw.rename(columns={'Pop': 'Pop_allocated', 'HH': 'HH_allocated'}).drop(columns=['bid']).sort_values('row') \
      .to_csv(os.path.join(out, 'Crosswalk_GIS_to_BBS2022.csv'), index=False)
    bbs.loc[need, ['District', 'Upazila', 'Parent', 'Level', 'Name', 'HH', 'Pop']].join(C.round(2)) \
       .to_csv(os.path.join(out, 'BBS2022_Units_Parsed.csv'), index_label='bbs_id')

    old_p = os.path.join(project, 'Data', 'submitted_dataset_not_included.csv')
    if os.path.exists(old_p):
        old = pd.read_csv(old_p)
        chg = final[['GID_4', 'District', 'Upazila', 'Union', 'Adm_Type']].copy()
        chg['Pop_old'] = old.Population; chg['Population'] = final.Population
        n = (chg.Pop_old != chg.Population).astype(int)
        for k in IND:
            chg[k + '_old'] = old[k]; chg[k] = final[k]; n += ((final[k] - old[k]).abs() > 0.05).astype(int)
        chg['n_fields_changed'] = n
        chg.to_csv(os.path.join(out, 'Dataset_Rebuild_Change_Log.csv'), index=False)
    print('done:', final.shape, 'population', final.Population.sum())

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--project', default=ROOT, help='repository root')
    ap.add_argument('--out', default=os.path.join(ROOT, 'Data', 'Excel_Sheets', 'Inputs', 'Census_BBS2022'))
    a = ap.parse_args(); main(a.project, a.out)
