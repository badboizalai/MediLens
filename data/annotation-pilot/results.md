# Pilot results: SYNTHETIC DEMO

> **SYNTHETIC DEMO. Not a real measurement.** The input is `synthetic-double-labelled.csv`, generated with a fixed seed (`generate_synthetic.py`) with injected disagreements. It only shows that the script works. The real pilot (100 samples, human annotators) is human work and will replace this file.

Command: `python tools/annotation/kappa.py data/annotation-pilot/synthetic-double-labelled.csv`

```
## laterality: n=99 kappa=0.861 -> PASS
observed=0.889 expected=0.201
excluded (only one annotator): SYN-056
  A=bilateral B=bilateral: 16
  A=bilateral B=unknown: 1
  A=left B=bilateral: 1
  A=left B=left: 17
  A=left B=right: 1
  A=left B=unknown: 1
  A=midline B=left: 1
  A=midline B=midline: 20
  A=midline B=right: 3
  A=right B=midline: 1
  A=right B=right: 17
  A=unknown B=bilateral: 1
  A=unknown B=left: 1
  A=unknown B=unknown: 18
## page_class: n=99 kappa=0.909 -> PASS
observed=0.919 expected=0.116
excluded (only one annotator): SYN-084
  A=dental_record B=dental_record: 7
  A=discharge_summary B=discharge_summary: 11
  A=imaging_report B=imaging_report: 12
  A=imaging_report B=pathology_report: 1
  A=lab_result B=dental_record: 1
  A=lab_result B=discharge_summary: 1
  A=lab_result B=lab_result: 13
  A=lab_result B=order_form: 1
  A=lab_result B=other: 1
  A=order_form B=order_form: 12
  A=order_form B=prescription: 1
  A=other B=order_form: 1
  A=other B=other: 11
  A=outpatient_form B=outpatient_form: 8
  A=pathology_report B=outpatient_form: 1
  A=pathology_report B=pathology_report: 7
  A=prescription B=prescription: 10
## region_code: n=98 kappa=0.877 -> PASS
observed=0.888 expected=0.085
excluded (only one annotator): SYN-029, SYN-055
  A=bone_sites B=bone_sites: 6
  A=breast_l B=breast_l: 8
  A=cor_lad B=cor_lad: 7
  A=cor_lad B=tooth_36: 1
  A=coronary_arteries B=coronary_arteries: 9
  A=coronary_arteries B=lung_l: 1
  A=kidney_l B=kidney_l: 6
  A=kidney_r B=kidney_r: 5
  A=kidney_r B=liver: 1
  A=liver B=liver: 8
  A=liver B=tooth_36: 1
  A=lung_l B=kidney_l: 1
  A=lung_l B=lung_l: 7
  A=lung_l B=organs: 1
  A=lung_l B=tooth_48: 1
  A=lung_r B=kidney_l: 1
  A=lung_r B=lung_r: 8
  A=organs B=organs: 7
  A=tooth_36 B=tooth_36: 8
  A=tooth_48 B=breast_l: 1
  A=tooth_48 B=liver: 1
  A=tooth_48 B=lung_l: 1
  A=tooth_48 B=tooth_48: 8
OVERALL (target 0.8): PASS
```
