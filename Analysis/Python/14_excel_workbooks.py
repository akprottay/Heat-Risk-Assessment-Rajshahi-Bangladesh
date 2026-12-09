"""
14_excel_workbooks.py

Collects the analysis dataset and every result table into two Excel workbooks for readers who do not use the code:
  * Data/Excel_Sheets/Analysis_Dataset.xlsx  - the 654 units x all indicators (sheet Data) and the data dictionary
  * Data/Excel_Sheets/Result_Tables.xlsx     - one sheet per result table (CSV files in Data/Excel_Sheets/Results/),
                                                with an Index sheet that names the article item each sheet belongs to
The CSV files stay the reference copies read by the scripts; the workbooks only repeat them.
Run after 02-13.

Usage: python Analysis/Python/14_excel_workbooks.py [--root <repository root>]
"""
import argparse, os
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repository root

# Results/<file> -> (sheet name <= 31 characters, article item)
TABLES = [
    ('Tables/Risk_Index.csv', 'Risk_Index', 'Unit-level H, E, S, AC, V, HR, rank and class (Tables 4, 5 and 8)'),
    ('Tables/Risk_Class_Summary.csv', 'Risk_Classes', 'Table 5'),
    ('Manuscript_Items/Table6_Top10_Units.csv', 'Top10_Units', 'Table 6'),
    ('Manuscript_Items/Table7_Top_Upazilas.csv', 'Top10_Upazilas', 'Table 7'),
    ('Manuscript_Items/Table7_All_Upazilas.csv', 'All_Upazilas', 'Table 7 (all upazilas/thanas); Fig. 4'),
    ('Supplementary/TabS_LISA_by_District.csv', 'LISA_by_District', 'Table 9; Table S21'),
    ('Manuscript_Items/Table10_Hotspot_Typology.csv', 'Hotspot_Typology', 'Table 10'),
    ('Manuscript_Items/Hotspot_Typology_by_unit.csv', 'Hotspot_Typology_Units', 'Table 10 (by unit)'),
    ('Supplementary/TabS_Crosswalk_Rules.csv', 'S03_Crosswalk_Rules', 'Table S3'),
    ('Supplementary/TabS_Unit_Diagnostics.csv', 'S05_Unit_Diagnostics', 'Table S5'),
    ('Tables/Indicator_Descriptives.csv', 'S07_Indicator_Stats', 'Table S7'),
    ('Tables/Indicator_VIF.csv', 'S08_VIF', 'Table S8'),
    ('Tables/Component_KMO_Bartlett.csv', 'S09_KMO_Bartlett', 'Table S9'),
    ('Supplementary/TabS_PCA_Eigen.csv', 'S10_PCA_Eigenvalues', 'Table S10'),
    ('Sensitivity/Weights_PCA_Entropy.csv', 'S11_Weights', 'Table S11'),
    ('Sensitivity/Model_Grid_Agreement.csv', 'S12_Model_Agreement', 'Table S12'),
    ('Sensitivity/Robustness_Data_Choices.csv', 'S13_Data_Choices', 'Table S13; Fig. 6a'),
    ('Sensitivity/Component_Importance.csv', 'S14_Component_Share', 'Table S14; Fig. 6b'),
    ('Supplementary/TabS_Certainty_by_District.csv', 'S15_Certainty_District', 'Table S15'),
    ('Tables/Hazard_Stability_Summary.csv', 'S16_Hazard_Stability', 'Table S16'),
    ('Tables/Hazard_Stability_by_Year.csv', 'S16_Hazard_by_Year', 'Table S16; Fig. 6c'),
    ('Tables/Hazard_Stability_Union_Frequency.csv', 'Hazard_Hot_Years_Units', 'Hazard stability by unit'),
    ('Tables/Validation_Summary.csv', 'S17_Validation', 'Table S17; Fig. 8'),
    ('Tables/Validation_D_BMD_Stations.csv', 'S18_BMD_Stations', 'Table S18'),
    ('Tables/Validation_E_RCCC_Wards.csv', 'S19_RCCC_Wards', 'Table S19'),
    ('Tables/Validation_A_Poverty_Upazila.csv', 'Valid_Poverty_Upazila', 'Fig. 8a'),
    ('Tables/Validation_C_ERA5_cells.csv', 'Valid_ERA5_Cells', 'Fig. 8'),
    ('Spatial/Global_Morans_I.csv', 'S20_Global_Moran', 'Table S20'),
    ('Spatial/LISA_HR.csv', 'LISA_by_Unit', 'Table 9; Fig. 5 (by unit)'),
    ('Supplementary/TabS_HighHigh_Units.csv', 'S22_HighHigh_Units', 'Table S22'),
    ('Sensitivity/Uncertainty_by_unit.csv', 'Certainty_by_Unit', 'Fig. 7; Fig. S4 (by unit)'),
    ('Sensitivity/Model_Grid_HR_by_unit.csv', 'Model_Grid_HR_by_Unit', 'Nine models, HR by unit'),
    ('Tables/Indicator_Correlation_Spearman.csv', 'Indicator_Correlation', 'Fig. S3'),
]


def style(path, wide=()):
    wb = load_workbook(path); hdr = PatternFill('solid', start_color='D9D9D9')
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                c.font = Font(name='Arial', size=9, bold=(c.row == 1))
        for c in ws[1]:
            c.fill = hdr; c.alignment = Alignment(wrap_text=True, vertical='top')
        ws.freeze_panes = 'A2'
        for col in range(1, ws.max_column + 1):
            head = str(ws.cell(1, col).value or '')
            ws.column_dimensions[get_column_letter(col)].width = 60 if head in wide else max(10, min(28, len(head) + 3))
    wb.save(path)


def main(root):
    X = os.path.join(root, 'Data', 'Excel_Sheets'); R = os.path.join(X, 'Results'); I = os.path.join(X, 'Inputs')
    # 1. analysis dataset
    p = os.path.join(X, 'Analysis_Dataset.xlsx')
    with pd.ExcelWriter(p, engine='openpyxl') as w:
        pd.read_csv(os.path.join(I, 'Analysis_Dataset.csv')).to_excel(w, sheet_name='Data', index=False)
        pd.read_csv(os.path.join(I, 'Analysis_Dataset_Dictionary.csv')).to_excel(w, sheet_name='Dictionary', index=False)
    style(p, wide=('definition', 'source')); print('saved', p)
    # 2. result tables
    p = os.path.join(X, 'Result_Tables.xlsx'); index = []
    with pd.ExcelWriter(p, engine='openpyxl') as w:
        pd.DataFrame(columns=['Sheet', 'Article item', 'Source file']).to_excel(w, sheet_name='Index', index=False)
        for f, sheet, item in TABLES:
            src = os.path.join(R, f)
            if not os.path.exists(src):
                print('missing', f); continue
            pd.read_csv(src).to_excel(w, sheet_name=sheet, index=False)
            index.append((sheet, item, 'Data/Excel_Sheets/Results/' + f))
        pd.DataFrame(index, columns=['Sheet', 'Article item', 'Source file']).to_excel(w, sheet_name='Index', index=False)
    style(p, wide=('Article item', 'Source file'))
    wb = load_workbook(p); ws = wb['Index']
    for r in range(2, ws.max_row + 1):   # each sheet name links to its sheet
        c = ws.cell(r, 1); c.hyperlink = f"#'{c.value}'!A1"; c.font = Font(name='Arial', size=9, color='0563C1', underline='single')
    wb.save(p); print('saved', p, len(index), 'tables')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--root', default=ROOT)
    main(ap.parse_args().root)
