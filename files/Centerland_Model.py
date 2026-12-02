"""Centerland Economics World Cup Finals: exact civil investment and elicited conflict forecast.
Run: python Centerland_Model.py
Examples: python Centerland_Model.py --pool log
          python Centerland_Model.py --scale 0.5
          python Centerland_Model.py --criterion regret
Dependencies: Python 3.12, numpy, scipy. This file has its own data and runs independently.
The complete archive also contains the simulations, map verification, dashboard and tests.
All monetary calculations use billions of US dollars, unless a variable ends in _m.
"""
import argparse, csv, io, json
from dataclasses import dataclass
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.special import expit,logit
YEARS=[2027,2028,2029,2030,2031]
T=len(YEARS)
K={'annual_budget_bn': 1.5, 'health_allocation_bn': 1.0, 'diplomacy_annual_bn': 1.0, 'diplomacy_reduction': 0.15, 'hardening_unit_bn': 0.3, 'hardening_loss_reduction': 0.5, 'hardening_opex_bn': 0.0, 'instalment_fee': 0.1, 'pass_price_bn': 3.0, 'pass_financed_bn': 3.3, 'pass_duration': 3, 'pass_reductions': [0.05, 0.1, 0.15], 'oil_annual_revenue_bn': 0.35, 'referendum_share': 0.83}
SOURCES=['Public', 'General', 'Finance', 'Intelligence', 'Industry']
GRADES=np.array([[1, 1, 3, 2, 1, 1], [3, 4, 2, 3, 2, 3], [3, 3, 3, 3, 3, 3], [4, 4, 3, 3, 3, 4], [2, 3, 0, 2, 1, 2]],float)
P=np.array([[0.05, 0.04, 0.03, 0.02, 0.02], [0.25, 0.2, 0.15, 0.1, 0.1], [0.15, 0.14, 0.13, 0.12, 0.11], [0.05, 0.1, 0.25, 0.3, 0.35], [0.6, 0.55, 0.5, 0.45, 0.4]],float)
REGIONAL_CSV="""cell,column,row,land,site,value_m,zone,prior_land,rural_patch_centres,valuation_note,damage_probability_if_war,conditional_loss_m,map_review
J1,J,1,Rural,,200,Very low,Rural,13,original visible category,0.1,20.0,mapped
K1,K,1,Rural,,200,Very low,Rural,58,original visible category,0.1,20.0,mapped
L1,L,1,Rural,,200,Very low,Rural,0,original visible category,0.1,20.0,thin border / inferred
M1,M,1,Rural,,200,Low,Rural,85,original visible category,0.15,30.0,mapped
N1,N,1,Rural,,200,Low,Rural,559,original visible category,0.15,30.0,mapped
O1,O,1,Rural,,200,Low,Rural,36,original visible category,0.15,30.0,mapped
AA1,AA,1,Mountain,,50,Very high,Mountain,0,contour; no qualifying grey patch,0.8,40.0,thin border / inferred
I2,I,2,River,,0,Water overlay,River,0,original visible category,,0,thin border / inferred
J2,J,2,Forest,,100,Very low,Forest,0,original visible category,0.1,10.0,mapped
K2,K,2,Forest,,100,Very low,Forest,0,original visible category,0.1,10.0,mapped
L2,L,2,Forest,,100,Very low,Forest,0,original visible category,0.1,10.0,mapped
M2,M,2,Forest,,100,Low,Forest,0,original visible category,0.15,15.0,mapped
N2,N,2,Forest,,100,Low,Forest,0,original visible category,0.15,15.0,mapped
O2,O,2,Rural,,200,Low,Rural,724,original visible category,0.15,30.0,mapped
P2,P,2,Rural,,200,Low,Rural,6,original visible category,0.15,30.0,mapped
S2,S,2,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,thin border / inferred
T2,T,2,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
U2,U,2,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
V2,V,2,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
W2,W,2,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,thin border / inferred
X2,X,2,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
Y2,Y,2,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
Z2,Z,2,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
AA2,AA,2,Mountain,,50,Very high,Mountain,0,contour; no qualifying grey patch,0.8,40.0,mapped
AB2,AB,2,Mountain,,50,Very high,Mountain,0,contour; no qualifying grey patch,0.8,40.0,mapped
AC2,AC,2,Mountain,,50,Very high,Mountain,0,contour; no qualifying grey patch,0.8,40.0,thin border / inferred
H3,H,3,Rural,,200,Very low,Rural,92,original visible category,0.1,20.0,mapped
I3,I,3,River,,0,Water overlay,River,0,original visible category,,0,mapped
J3,J,3,Rural,,200,Very low,Mountain,536,rural fill plus contour; higher value,0.1,20.0,mapped
K3,K,3,Rural,,200,Very low,Mountain,286,rural fill plus contour; higher value,0.1,20.0,mapped
L3,L,3,Rural,,200,Very low,Mountain,560,rural fill plus contour; higher value,0.1,20.0,mapped
M3,M,3,Forest,,100,Low,Forest,0,original visible category,0.15,15.0,mapped
N3,N,3,Rural,,200,Low,Rural,854,original visible category,0.15,30.0,mapped
O3,O,3,Rural,,200,Low,Rural,870,original visible category,0.15,30.0,mapped
P3,P,3,Airport,northern airstrip,1200,Low,Airport,0,original visible category,0.15,180.0,mapped
Q3,Q,3,Airport,northern airstrip,1200,Low,Airport,0,original visible category,0.15,180.0,mapped
R3,R,3,Mountain,,50,Low,Mountain,0,contour; no qualifying grey patch,0.15,7.5,mapped
S3,S,3,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
T3,T,3,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
U3,U,3,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
V3,V,3,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
W3,W,3,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
X3,X,3,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
Y3,Y,3,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
Z3,Z,3,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
AA3,AA,3,Mountain,,50,Very high,Mountain,0,contour; no qualifying grey patch,0.8,40.0,mapped
AB3,AB,3,Mountain,,50,Very high,Mountain,0,contour; no qualifying grey patch,0.8,40.0,mapped
AC3,AC,3,City,border town,1600,Very high,City,0,original visible category,0.8,1280.0,mapped
AD3,AD,3,City,border town,1600,Very high,City,0,original visible category,0.8,1280.0,mapped
H4,H,4,Rural,,200,Very low,Mountain,332,rural fill plus contour; higher value,0.1,20.0,mapped
I4,I,4,Bridge,north bridge,2000,High,Bridge,0,original visible category,0.4,800.0,mapped
J4,J,4,Forest,,100,Very low,Forest,0,original visible category,0.1,10.0,mapped
K4,K,4,Mountain,,50,Very low,Mountain,0,contour; no qualifying grey patch,0.1,5.0,mapped
L4,L,4,Rural,,200,Very low,Mountain,298,rural fill plus contour; higher value,0.1,20.0,mapped
M4,M,4,Rural,,200,Low,Mountain,922,rural fill plus contour; higher value,0.15,30.0,mapped
N4,N,4,Rural,,200,Low,Rural,846,original visible category,0.15,30.0,mapped
O4,O,4,Rural,,200,Low,Rural,565,original visible category,0.15,30.0,mapped
P4,P,4,Rural,,200,Low,Mountain,148,rural fill plus contour; higher value,0.15,30.0,mapped
Q4,Q,4,Mountain,,50,Low,Mountain,0,contour; no qualifying grey patch,0.15,7.5,mapped
R4,R,4,Mountain,,50,Low,Mountain,0,contour; no qualifying grey patch,0.15,7.5,mapped
S4,S,4,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
T4,T,4,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
U4,U,4,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
V4,V,4,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
W4,W,4,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
X4,X,4,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
Y4,Y,4,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
Z4,Z,4,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
AA4,AA,4,Mountain,,50,Very high,Mountain,2,contour; no qualifying grey patch,0.8,40.0,mapped
AB4,AB,4,Mountain,,50,Very high,Mountain,0,contour; no qualifying grey patch,0.8,40.0,mapped
AC4,AC,4,Mountain,,50,Very high,Mountain,0,contour; no qualifying grey patch,0.8,40.0,mapped
AD4,AD,4,City,border town,1600,Very high,City,0,original visible category,0.8,1280.0,mapped
AE4,AE,4,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
AF4,AF,4,Rural,,200,Very high,Rural,0,original visible category,0.8,160.0,mapped
G5,G,5,Rural,,200,Very low,Rural,0,original visible category,0.1,20.0,mapped
H5,H,5,River,,0,Water overlay,River,0,original visible category,,0,mapped
I5,I,5,River,,0,Water overlay,River,0,original visible category,,0,mapped
J5,J,5,Rural,,200,Very low,Mountain,244,rural fill plus contour; higher value,0.1,20.0,mapped
K5,K,5,Mountain,,50,Very low,Mountain,9,contour; no qualifying grey patch,0.1,5.0,mapped
L5,L,5,Rural,,200,Very low,Mountain,438,rural fill plus contour; higher value,0.1,20.0,mapped
M5,M,5,City,university,1600,Low,City,0,original visible category,0.15,240.0,mapped
N5,N,5,City,university,1600,Low,City,0,original visible category,0.15,240.0,mapped
O5,O,5,Rural,,200,Low,Rural,869,original visible category,0.15,30.0,mapped
P5,P,5,Forest,,100,Low,Forest,0,original visible category,0.15,15.0,mapped
Q5,Q,5,Forest,,100,Low,Forest,0,original visible category,0.15,15.0,mapped
R5,R,5,Mountain,,50,Low,Mountain,0,contour; no qualifying grey patch,0.15,7.5,mapped
S5,S,5,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
T5,T,5,Reservoir,reservoir,1600,Medium,Reservoir,0,original visible category,0.25,400.0,mapped
U5,U,5,Reservoir,reservoir,1600,Medium,Reservoir,0,original visible category,0.25,400.0,mapped
V5,V,5,Reservoir,reservoir,1600,Medium,Reservoir,0,original visible category,0.25,400.0,mapped
W5,W,5,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
X5,X,5,Rural,,200,Medium,Mountain,51,rural fill plus contour; higher value,0.25,50.0,mapped
Y5,Y,5,Industrial,steel works,2400,Very high,Industrial,0,original visible category,0.8,1920.0,mapped
Z5,Z,5,Industrial,steel works,2400,Very high,Industrial,0,original visible category,0.8,1920.0,mapped
AA5,AA,5,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
AB5,AB,5,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
AC5,AC,5,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
AD5,AD,5,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
AE5,AE,5,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
AF5,AF,5,Rural,,200,Very high,Rural,499,original visible category,0.8,160.0,mapped
F6,F,6,Forest,,100,High,Forest,0,original visible category,0.4,40.0,mapped
G6,G,6,River,,0,Water overlay,River,0,original visible category,,0,mapped
H6,H,6,River,,0,Water overlay,River,0,original visible category,,0,mapped
I6,I,6,Rural,,200,Very low,Rural,812,original visible category,0.1,20.0,mapped
J6,J,6,City,castle,1600,Very low,City,0,original visible category,0.1,160.0,mapped
K6,K,6,Rural,,200,Very low,Mountain,753,rural fill plus contour; higher value,0.1,20.0,mapped
L6,L,6,Rural,,200,Very low,Mountain,585,rural fill plus contour; higher value,0.1,20.0,mapped
M6,M,6,Rural,,200,Low,Mountain,620,rural fill plus contour; higher value,0.15,30.0,mapped
N6,N,6,City,university,1600,Low,City,0,original visible category,0.15,240.0,mapped
O6,O,6,Rural,,200,Low,Rural,731,original visible category,0.15,30.0,mapped
P6,P,6,Rural,,200,Low,Mountain,299,rural fill plus contour; higher value,0.15,30.0,mapped
Q6,Q,6,Forest,,100,Low,Forest,0,original visible category,0.15,15.0,mapped
R6,R,6,Mountain,,50,Low,Mountain,0,contour; no qualifying grey patch,0.15,7.5,mapped
S6,S,6,Rural,,200,Medium,Mountain,62,rural fill plus contour; higher value,0.25,50.0,mapped
T6,T,6,Industrial,dam,2400,Medium,Industrial,0,original visible category,0.25,600.0,mapped
U6,U,6,Industrial,dam,2400,Medium,Industrial,0,original visible category,0.25,600.0,mapped
V6,V,6,Industrial,dam,2400,Medium,Industrial,0,original visible category,0.25,600.0,mapped
W6,W,6,Rural,,200,Medium,Mountain,417,rural fill plus contour; higher value,0.25,50.0,mapped
X6,X,6,Rural,,200,Medium,Mountain,600,rural fill plus contour; higher value,0.25,50.0,mapped
Y6,Y,6,Rural,,200,Very high,Rural,691,original visible category,0.8,160.0,mapped
Z6,Z,6,Industrial,steel works,2400,Very high,Industrial,0,original visible category,0.8,1920.0,mapped
AA6,AA,6,Rural,,200,Very high,Mountain,368,rural fill plus contour; higher value,0.8,160.0,mapped
AB6,AB,6,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
AC6,AC,6,Rural,,200,Very high,Mountain,243,rural fill plus contour; higher value,0.8,160.0,mapped
AD6,AD,6,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
AE6,AE,6,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
AF6,AF,6,Rural,,200,Very high,Rural,28,original visible category,0.8,160.0,mapped
B7,B,7,Rural,,200,High,Rural,0,original visible category,0.4,80.0,mapped
C7,C,7,Rural,,200,High,Rural,0,original visible category,0.4,80.0,mapped
D7,D,7,Forest,,100,High,Forest,0,original visible category,0.4,40.0,thin border / inferred
E7,E,7,Rural,,200,High,Rural,199,original visible category,0.4,80.0,mapped
F7,F,7,Rural,,200,High,Mountain,658,rural fill plus contour; higher value,0.4,80.0,mapped
G7,G,7,River,,0,Water overlay,River,0,original visible category,,0,mapped
H7,H,7,Rural,,200,Very low,Rural,861,original visible category,0.1,20.0,mapped
I7,I,7,Rural,,200,Very low,Rural,871,original visible category,0.1,20.0,mapped
J7,J,7,Rural,,200,Very low,Mountain,456,rural fill plus contour; higher value,0.1,20.0,mapped
K7,K,7,Forest,,100,Very low,Forest,0,original visible category,0.1,10.0,mapped
L7,L,7,Forest,,100,Very low,Forest,0,original visible category,0.1,10.0,mapped
M7,M,7,Rural,,200,Low,Mountain,242,rural fill plus contour; higher value,0.15,30.0,mapped
N7,N,7,Rural,,200,Low,Mountain,870,rural fill plus contour; higher value,0.15,30.0,mapped
O7,O,7,Rural,,200,Low,Rural,900,original visible category,0.15,30.0,mapped
P7,P,7,City,midtown,1600,Low,City,0,original visible category,0.15,240.0,mapped
Q7,Q,7,City,midtown,1600,Low,City,0,original visible category,0.15,240.0,mapped
R7,R,7,Rural,,200,Low,Mountain,559,rural fill plus contour; higher value,0.15,30.0,mapped
S7,S,7,Rural,,200,Medium,Mountain,660,rural fill plus contour; higher value,0.25,50.0,mapped
T7,T,7,Rural,,200,Medium,Rural,899,original visible category,0.25,50.0,mapped
U7,U,7,River,,0,Water overlay,River,0,original visible category,,0,mapped
V7,V,7,Rural,,200,Medium,Rural,870,original visible category,0.25,50.0,mapped
W7,W,7,Rural,,200,Medium,Rural,894,original visible category,0.25,50.0,mapped
X7,X,7,Rural,,200,Medium,Rural,897,original visible category,0.25,50.0,mapped
Y7,Y,7,Rural,,200,Very high,Rural,896,original visible category,0.8,160.0,mapped
Z7,Z,7,Rural,,200,Very high,Mountain,604,rural fill plus contour; higher value,0.8,160.0,mapped
AA7,AA,7,Mountain,,50,Very high,Mountain,1,contour; no qualifying grey patch,0.8,40.0,mapped
AB7,AB,7,Mountain,,50,Very high,Mountain,0,contour; no qualifying grey patch,0.8,40.0,mapped
AC7,AC,7,Mountain,,50,Very high,Mountain,0,contour; no qualifying grey patch,0.8,40.0,mapped
AD7,AD,7,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
AE7,AE,7,Forest,,100,Very high,Forest,0,original visible category,0.8,80.0,mapped
A8,A,8,Rural,,200,High,Rural,0,original visible category,0.4,80.0,mapped
B8,B,8,Forest,,100,High,Forest,0,original visible category,0.4,40.0,mapped
C8,C,8,Rural,,200,High,Rural,812,original visible category,0.4,80.0,mapped
D8,D,8,Rural,,200,High,Rural,812,original visible category,0.4,80.0,mapped
E8,E,8,Rural,,200,High,Rural,839,original visible category,0.4,80.0,mapped
F8,F,8,Rural,,200,High,Rural,729,original visible category,0.4,80.0,mapped
G8,G,8,Bridge,central bridge,2000,High,Bridge,0,original visible category,0.4,800.0,mapped
H8,H,8,Rural,,200,Very low,Rural,739,original visible category,0.1,20.0,mapped
I8,I,8,Rural,,200,Very low,Rural,812,original visible category,0.1,20.0,mapped
J8,J,8,Rural,,200,Very low,Mountain,835,rural fill plus contour; higher value,0.1,20.0,mapped
K8,K,8,Rural,,200,Very low,Mountain,343,rural fill plus contour; higher value,0.1,20.0,mapped
L8,L,8,Forest,,100,Very low,Forest,0,original visible category,0.1,10.0,mapped
M8,M,8,Rural,,200,Low,Mountain,370,rural fill plus contour; higher value,0.15,30.0,mapped
N8,N,8,Rural,,200,Low,Mountain,840,rural fill plus contour; higher value,0.15,30.0,mapped
O8,O,8,City,midtown,1600,Low,City,0,original visible category,0.15,240.0,mapped
P8,P,8,City,midtown,1600,Low,City,0,original visible category,0.15,240.0,mapped
Q8,Q,8,City,midtown,1600,Low,City,0,original visible category,0.15,240.0,mapped
R8,R,8,City,midtown,1600,Low,City,0,original visible category,0.15,240.0,mapped
S8,S,8,Rural,,200,Low,Rural,812,original visible category,0.15,30.0,mapped
T8,T,8,Rural,,200,Low,Rural,742,original visible category,0.15,30.0,mapped
U8,U,8,Bridge,east bridge,2000,High,Bridge,0,original visible category,0.4,800.0,mapped
V8,V,8,Bridge,east bridge,2000,High,Bridge,0,original visible category,0.4,800.0,mapped
W8,W,8,Rural,,200,High,Rural,730,original visible category,0.4,80.0,mapped
X8,X,8,City,east city,1600,High,City,0,original visible category,0.4,640.0,mapped
Y8,Y,8,City,east city,1600,High,City,0,original visible category,0.4,640.0,mapped
Z8,Z,8,Rural,,200,High,Mountain,497,rural fill plus contour; higher value,0.4,80.0,mapped
AA8,AA,8,Mountain,,50,High,Mountain,0,contour; no qualifying grey patch,0.4,20.0,mapped
AB8,AB,8,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
AC8,AC,8,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
AD8,AD,8,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
AE8,AE,8,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
A9,A,9,Rural,,200,High,Rural,216,original visible category,0.4,80.0,mapped
B9,B,9,Rural,,200,High,Rural,868,original visible category,0.4,80.0,mapped
C9,C,9,Rural,,200,High,Rural,840,original visible category,0.4,80.0,mapped
D9,D,9,Industrial,oil refinery,2400,High,Industrial,0,original visible category,0.4,960.0,mapped
E9,E,9,Industrial,oil refinery,2400,High,Industrial,0,original visible category,0.4,960.0,mapped
F9,F,9,Rural,,200,High,Rural,555,original visible category,0.4,80.0,mapped
G9,G,9,River,,0,Water overlay,River,0,original visible category,,0,mapped
H9,H,9,River,,0,Water overlay,River,0,original visible category,,0,mapped
I9,I,9,Rural,,200,Very low,Rural,812,original visible category,0.1,20.0,mapped
J9,J,9,Industrial,data centre,2400,Very high,Industrial,0,original visible category,0.8,1920.0,mapped
K9,K,9,Industrial,data centre,2400,Very high,Industrial,0,original visible category,0.8,1920.0,mapped
L9,L,9,Rural,,200,Very low,Mountain,639,rural fill plus contour; higher value,0.1,20.0,mapped
M9,M,9,Rural,,200,Low,Mountain,764,rural fill plus contour; higher value,0.15,30.0,mapped
N9,N,9,Rural,,200,Low,Rural,870,original visible category,0.15,30.0,mapped
O9,O,9,City,midtown,1600,Low,City,0,original visible category,0.15,240.0,mapped
P9,P,9,City,midtown,1600,Low,City,0,original visible category,0.15,240.0,mapped
Q9,Q,9,Rural,,200,Low,Rural,836,original visible category,0.15,30.0,mapped
R9,R,9,Rural,,200,Low,Rural,958,original visible category,0.15,30.0,mapped
S9,S,9,Rural,,200,Low,Rural,840,original visible category,0.15,30.0,mapped
T9,T,9,Rural,,200,Low,Rural,867,original visible category,0.15,30.0,mapped
U9,U,9,Rural,,200,Low,Rural,253,original visible category,0.15,30.0,mapped
V9,V,9,River,,0,Water overlay,River,0,original visible category,,0,mapped
W9,W,9,City,east city,1600,High,City,0,original visible category,0.4,640.0,mapped
X9,X,9,City,east city,1600,High,City,0,original visible category,0.4,640.0,mapped
Y9,Y,9,City,east city,1600,High,City,0,original visible category,0.4,640.0,mapped
Z9,Z,9,City,east city,1600,High,City,0,original visible category,0.4,640.0,mapped
AA9,AA,9,Rural,,200,High,Mountain,50,rural fill plus contour; higher value,0.4,80.0,mapped
AB9,AB,9,Forest,,100,Medium,Forest,0,original visible category,0.25,25.0,mapped
AC9,AC,9,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
AD9,AD,9,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
A10,A,10,Forest,,100,High,Forest,0,original visible category,0.4,40.0,mapped
B10,B,10,Forest,,100,High,Forest,0,original visible category,0.4,40.0,mapped
C10,C,10,Forest,,100,High,Forest,0,original visible category,0.4,40.0,mapped
D10,D,10,Rural,,200,High,Rural,551,original visible category,0.4,80.0,mapped
E10,E,10,Rural,,200,High,Rural,540,original visible category,0.4,80.0,mapped
F10,F,10,Rural,,200,High,Rural,839,original visible category,0.4,80.0,mapped
G10,G,10,Rural,,200,Low,Rural,840,original visible category,0.15,30.0,mapped
H10,H,10,River,,0,Water overlay,River,0,original visible category,,0,mapped
I10,I,10,River,,0,Water overlay,River,0,original visible category,,0,mapped
J10,J,10,Rural,,200,Low,Rural,570,original visible category,0.15,30.0,mapped
K10,K,10,Rural,,200,Medium,Rural,570,original visible category,0.25,50.0,mapped
L10,L,10,Rural,,200,Medium,Rural,840,original visible category,0.25,50.0,mapped
M10,M,10,Rural,,200,Medium,Rural,895,original visible category,0.25,50.0,mapped
N10,N,10,Rural,,200,Medium,Rural,812,original visible category,0.25,50.0,mapped
O10,O,10,Rural,,200,Medium,Rural,870,original visible category,0.25,50.0,mapped
P10,P,10,Rural,,200,Medium,Rural,870,original visible category,0.25,50.0,mapped
Q10,Q,10,Rural,,200,Medium,Rural,812,original visible category,0.25,50.0,mapped
R10,R,10,Forest,,100,Medium,Forest,0,original visible category,0.25,25.0,mapped
S10,S,10,Forest,,100,Medium,Forest,0,original visible category,0.25,25.0,mapped
T10,T,10,Rural,,200,Medium,Rural,649,original visible category,0.25,50.0,mapped
U10,U,10,Forest,,100,Medium,Forest,0,original visible category,0.25,25.0,thin border / inferred
X10,X,10,City,east city,1600,High,City,0,original visible category,0.4,640.0,thin border / inferred
Y10,Y,10,City,east city,1600,High,City,0,original visible category,0.4,640.0,mapped
Z10,Z,10,Rural,,200,High,Rural,665,original visible category,0.4,80.0,mapped
AA10,AA,10,Rural,,200,High,Mountain,368,rural fill plus contour; higher value,0.4,80.0,mapped
AB10,AB,10,Forest,,100,Medium,Forest,0,original visible category,0.25,25.0,mapped
AC10,AC,10,Forest,,100,Medium,Forest,0,original visible category,0.25,25.0,mapped
AD10,AD,10,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
A11,A,11,Rural,,200,High,Rural,674,original visible category,0.4,80.0,mapped
B11,B,11,Rural,,200,High,Rural,869,original visible category,0.4,80.0,mapped
C11,C,11,Airport,capital airport,1200,High,Airport,0,original visible category,0.4,480.0,mapped
D11,D,11,Airport,capital airport,1200,High,Airport,0,original visible category,0.4,480.0,mapped
E11,E,11,Airport,capital airport,1200,High,Airport,0,original visible category,0.4,480.0,mapped
F11,F,11,Rural,,200,High,Rural,868,original visible category,0.4,80.0,mapped
G11,G,11,Rural,,200,Low,Rural,868,original visible category,0.15,30.0,mapped
H11,H,11,Rural,,200,Low,Rural,865,original visible category,0.15,30.0,mapped
I11,I,11,River,,0,Water overlay,River,0,original visible category,,0,mapped
J11,J,11,Rural,,200,Low,Rural,870,original visible category,0.15,30.0,mapped
K11,K,11,Industrial,power station,2400,Very high,Industrial,0,original visible category,0.8,1920.0,mapped
L11,L,11,Rural,,200,Medium,Rural,870,original visible category,0.25,50.0,mapped
M11,M,11,Rural,,200,Medium,Rural,924,original visible category,0.25,50.0,mapped
N11,N,11,Rural,,200,Medium,Rural,870,original visible category,0.25,50.0,mapped
O11,O,11,Industrial,mine,2400,Medium,Industrial,0,original visible category,0.25,600.0,mapped
P11,P,11,Industrial,mine,2400,Medium,Industrial,0,original visible category,0.25,600.0,mapped
Q11,Q,11,Rural,,200,Medium,Rural,841,original visible category,0.25,50.0,mapped
R11,R,11,Forest,,100,Medium,Forest,0,original visible category,0.25,25.0,mapped
S11,S,11,Forest,,100,Medium,Forest,0,original visible category,0.25,25.0,mapped
T11,T,11,Forest,,100,Medium,Forest,0,original visible category,0.25,25.0,mapped
Z11,Z,11,Rural,,200,High,Rural,0,original visible category,0.4,80.0,thin border / inferred
AA11,AA,11,Forest,,100,High,Forest,0,original visible category,0.4,40.0,mapped
AB11,AB,11,Forest,,100,Medium,Forest,0,original visible category,0.25,25.0,mapped
AC11,AC,11,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,mapped
AD11,AD,11,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,thin border / inferred
A12,A,12,Rural,,200,High,Rural,457,original visible category,0.4,80.0,mapped
B12,B,12,Rural,,200,High,Rural,839,original visible category,0.4,80.0,mapped
C12,C,12,Rural,,200,High,Rural,597,original visible category,0.4,80.0,mapped
D12,D,12,Capital,capital,3200,High,Capital,0,original visible category,0.4,1280.0,mapped
E12,E,12,Capital,capital,3200,High,Capital,0,original visible category,0.4,1280.0,mapped
F12,F,12,Rural,,200,High,Rural,839,original visible category,0.4,80.0,mapped
G12,G,12,Rural,,200,Low,Rural,839,original visible category,0.15,30.0,mapped
H12,H,12,River,,0,Water overlay,River,0,original visible category,,0,mapped
I12,I,12,River,,0,Water overlay,River,0,original visible category,,0,mapped
J12,J,12,Rural,,200,Low,Rural,840,original visible category,0.15,30.0,mapped
K12,K,12,Industrial,power station,2400,Very high,Industrial,0,original visible category,0.8,1920.0,mapped
L12,L,12,Industrial,power station,2400,Very high,Industrial,0,original visible category,0.8,1920.0,mapped
M12,M,12,Rural,,200,Medium,Rural,868,original visible category,0.25,50.0,mapped
N12,N,12,Rural,,200,Medium,Rural,812,original visible category,0.25,50.0,mapped
O12,O,12,Rural,,200,Medium,Rural,822,original visible category,0.25,50.0,mapped
P12,P,12,Industrial,mine,2400,Medium,Industrial,0,original visible category,0.25,600.0,mapped
Q12,Q,12,Industrial,mine,2400,Medium,Industrial,0,original visible category,0.25,600.0,mapped
R12,R,12,Rural,,200,Medium,Rural,383,original visible category,0.25,50.0,mapped
S12,S,12,Rural,,200,Medium,Rural,8,original visible category,0.25,50.0,mapped
AB12,AB,12,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,thin border / inferred
AC12,AC,12,Mountain,,50,Medium,Mountain,0,contour; no qualifying grey patch,0.25,12.5,thin border / inferred
A13,A,13,Rural,,200,High,Rural,244,original visible category,0.4,80.0,mapped
B13,B,13,Rural,,200,High,Rural,869,original visible category,0.4,80.0,mapped
C13,C,13,Capital,capital,3200,High,Capital,0,original visible category,0.4,1280.0,mapped
D13,D,13,Capital,capital,3200,High,Capital,0,original visible category,0.4,1280.0,mapped
E13,E,13,Capital,capital,3200,High,Capital,0,original visible category,0.4,1280.0,mapped
F13,F,13,Capital,capital,3200,High,Capital,0,original visible category,0.4,1280.0,mapped
G13,G,13,Bridge,capital bridge,2000,High,Bridge,0,original visible category,0.4,800.0,mapped
H13,H,13,Bridge,capital bridge,2000,High,Bridge,0,original visible category,0.4,800.0,mapped
I13,I,13,Rural,,200,Low,Rural,751,original visible category,0.15,30.0,mapped
J13,J,13,Rural,,200,Low,Rural,656,original visible category,0.15,30.0,mapped
K13,K,13,Rural,,200,Medium,Rural,544,original visible category,0.25,50.0,mapped
L13,L,13,Rural,,200,Medium,Rural,648,original visible category,0.25,50.0,mapped
M13,M,13,Rural,,200,Medium,Rural,832,original visible category,0.25,50.0,mapped
N13,N,13,Rural,,200,Medium,Rural,374,original visible category,0.25,50.0,mapped
O13,O,13,Rural,,200,Medium,Rural,5,original visible category,0.25,50.0,mapped
Q13,Q,13,Rural,,200,Medium,Rural,0,original visible category,0.25,50.0,thin border / inferred
A14,A,14,Rural,,200,High,Rural,0,original visible category,0.4,80.0,thin border / inferred
B14,B,14,Rural,,200,High,Mountain,152,rural fill plus contour; higher value,0.4,80.0,mapped
C14,C,14,Capital,capital,3200,High,Capital,0,original visible category,0.4,1280.0,mapped
D14,D,14,Capital,capital,3200,High,Capital,0,original visible category,0.4,1280.0,mapped
E14,E,14,Capital,capital,3200,High,Capital,0,original visible category,0.4,1280.0,mapped
F14,F,14,Rural,,200,High,Mountain,129,rural fill plus contour; higher value,0.4,80.0,mapped
G14,G,14,River,,0,Water overlay,River,0,original visible category,,0,mapped
H14,H,14,Rural,,200,Low,Rural,416,original visible category,0.15,30.0,mapped
I14,I,14,Rural,,200,Low,Rural,792,original visible category,0.15,30.0,mapped
J14,J,14,Forest,,100,Low,Forest,0,original visible category,0.15,15.0,mapped
K14,K,14,Forest,,100,Medium,Forest,0,original visible category,0.25,25.0,mapped
L14,L,14,Rural,,200,Medium,Rural,0,original visible category,0.25,50.0,mapped
M14,M,14,Rural,,200,Medium,Rural,0,original visible category,0.25,50.0,thin border / inferred
C15,C,15,Mountain,,50,High,Mountain,0,contour; no qualifying grey patch,0.4,20.0,mapped
D15,D,15,Capital,capital,3200,High,Capital,0,original visible category,0.4,1280.0,mapped
E15,E,15,Mountain,,50,High,Mountain,0,contour; no qualifying grey patch,0.4,20.0,mapped
F15,F,15,Mountain,,50,High,Mountain,0,contour; no qualifying grey patch,0.4,20.0,mapped
G15,G,15,River,,0,Water overlay,River,0,original visible category,,0,mapped
H15,H,15,River,,0,Water overlay,River,0,original visible category,,0,mapped
I15,I,15,Rural,,200,Low,Rural,812,original visible category,0.15,30.0,mapped
J15,J,15,Rural,,200,Low,Rural,831,original visible category,0.15,30.0,mapped
K15,K,15,Forest,,100,Medium,Forest,0,original visible category,0.25,25.0,mapped
D16,D,16,Mountain,,50,High,Mountain,0,contour; no qualifying grey patch,0.4,20.0,thin border / inferred
E16,E,16,Mountain,,50,High,Mountain,0,contour; no qualifying grey patch,0.4,20.0,mapped
F16,F,16,Mountain,,50,High,Mountain,0,contour; no qualifying grey patch,0.4,20.0,mapped
G16,G,16,Mountain,,50,Low,Mountain,0,contour; no qualifying grey patch,0.15,7.5,mapped
H16,H,16,River,,0,Water overlay,River,0,original visible category,,0,mapped
I16,I,16,River,,0,Water overlay,River,0,original visible category,,0,mapped
J16,J,16,Rural,,200,Low,Rural,0,original visible category,0.15,30.0,mapped
"""
PLANNER_CSV="""cell,column,row,land,site,value_m,zone,mountainous,damage_probability_if_war,conditional_loss_m
J1,J,1,Rural,,200,Very low,No,0.1,20.0
K1,K,1,Rural,,200,Very low,No,0.1,20.0
L1,L,1,Rural,,200,Very low,No,0.1,20.0
M1,M,1,Rural,,200,Low,No,0.15,30.00
N1,N,1,Rural,,200,Low,No,0.15,30.00
O1,O,1,Rural,,200,Low,No,0.15,30.00
AA1,AA,1,Mountain,,50,Very high,Yes,0.8,40.0
I2,I,2,River,,0,Water overlay,No,,0
J2,J,2,Forest,,100,Very low,No,0.1,10.0
K2,K,2,Forest,,100,Very low,Yes,0.1,10.0
L2,L,2,Forest,,100,Very low,Yes,0.1,10.0
M2,M,2,Forest,,100,Low,No,0.15,15.00
N2,N,2,Forest,,100,Low,No,0.15,15.00
O2,O,2,Rural,,200,Low,No,0.15,30.00
P2,P,2,Rural,,200,Low,No,0.15,30.00
S2,S,2,Mountain,,50,Medium,Yes,0.25,12.50
T2,T,2,Mountain,,50,Medium,Yes,0.25,12.50
U2,U,2,Mountain,,50,Medium,Yes,0.25,12.50
V2,V,2,Mountain,,50,Medium,Yes,0.25,12.50
X2,X,2,Rural,,200,Medium,Yes,0.25,50.00
Y2,Y,2,Forest,,100,Very high,Yes,0.8,80.0
Z2,Z,2,Forest,,100,Very high,Yes,0.8,80.0
AA2,AA,2,Mountain,,50,Very high,Yes,0.8,40.0
AB2,AB,2,Mountain,,50,Very high,Yes,0.8,40.0
AC2,AC,2,Mountain,,50,Very high,Yes,0.8,40.0
H3,H,3,Rural,,200,Very low,No,0.1,20.0
I3,I,3,River,,0,Water overlay,No,,0
J3,J,3,Rural,,200,Very low,Yes,0.1,20.0
K3,K,3,Rural,,200,Very low,Yes,0.1,20.0
L3,L,3,Rural,,200,Very low,Yes,0.1,20.0
M3,M,3,Forest,,100,Low,No,0.15,15.00
N3,N,3,Rural,,200,Low,No,0.15,30.00
O3,O,3,Rural,,200,Low,No,0.15,30.00
P3,P,3,Airport,Northern Airstrip,1200,Low,No,0.15,180.00
Q3,Q,3,Airport,Northern Airstrip,1200,Low,No,0.15,180.00
R3,R,3,Rural,,200,Low,Yes,0.15,30.00
S3,S,3,Mountain,,50,Medium,Yes,0.25,12.50
T3,T,3,Mountain,,50,Medium,Yes,0.25,12.50
U3,U,3,Mountain,,50,Medium,Yes,0.25,12.50
V3,V,3,Mountain,,50,Medium,Yes,0.25,12.50
W3,W,3,Mountain,,50,Medium,Yes,0.25,12.50
X3,X,3,Rural,,200,Medium,Yes,0.25,50.00
Y3,Y,3,Forest,,100,Very high,Yes,0.8,80.0
Z3,Z,3,Forest,,100,Very high,Yes,0.8,80.0
AA3,AA,3,Mountain,,50,Very high,Yes,0.8,40.0
AB3,AB,3,Mountain,,50,Very high,Yes,0.8,40.0
AC3,AC,3,City,Border Town,1600,Very high,No,0.8,1280.0
AD3,AD,3,City,Border Town,1600,Very high,No,0.8,1280.0
H4,H,4,Rural,,200,Very low,Yes,0.1,20.0
I4,I,4,Bridge,North Bridge,2000,High,No,0.4,800.0
J4,J,4,Forest,,100,Very low,Yes,0.1,10.0
K4,K,4,Rural,,200,Very low,Yes,0.1,20.0
L4,L,4,Rural,,200,Very low,Yes,0.1,20.0
M4,M,4,Rural,,200,Low,Yes,0.15,30.00
N4,N,4,Rural,,200,Low,No,0.15,30.00
O4,O,4,Rural,,200,Low,No,0.15,30.00
P4,P,4,Rural,,200,Low,Yes,0.15,30.00
Q4,Q,4,Rural,,200,Low,Yes,0.15,30.00
R4,R,4,Rural,,200,Low,Yes,0.15,30.00
S4,S,4,Mountain,,50,Medium,Yes,0.25,12.50
T4,T,4,Mountain,,50,Medium,Yes,0.25,12.50
U4,U,4,Mountain,,50,Medium,Yes,0.25,12.50
V4,V,4,Mountain,,50,Medium,Yes,0.25,12.50
W4,W,4,Mountain,,50,Medium,Yes,0.25,12.50
X4,X,4,Rural,,200,Medium,Yes,0.25,50.00
Y4,Y,4,Forest,,100,Very high,Yes,0.8,80.0
Z4,Z,4,Forest,,100,Very high,Yes,0.8,80.0
AA4,AA,4,Rural,,200,Very high,Yes,0.8,160.0
AB4,AB,4,Rural,,200,Very high,Yes,0.8,160.0
AC4,AC,4,Rural,,200,Very high,Yes,0.8,160.0
AD4,AD,4,City,Border Town,1600,Very high,No,0.8,1280.0
AE4,AE,4,Forest,,100,Very high,No,0.8,80.0
AF4,AF,4,Rural,,200,Very high,No,0.8,160.0
G5,G,5,Rural,,200,Very low,Yes,0.1,20.0
H5,H,5,River,,0,Water overlay,No,,0
I5,I,5,River,,0,Water overlay,No,,0
J5,J,5,Rural,,200,Very low,Yes,0.1,20.0
K5,K,5,Rural,,200,Very low,Yes,0.1,20.0
L5,L,5,Rural,,200,Very low,Yes,0.1,20.0
M5,M,5,City,University,1600,Low,No,0.15,240.00
N5,N,5,City,University,1600,Low,No,0.15,240.00
O5,O,5,Rural,,200,Low,Yes,0.15,30.00
P5,P,5,Forest,,100,Low,Yes,0.15,15.00
Q5,Q,5,Forest,,100,Low,Yes,0.15,15.00
R5,R,5,Mountain,,50,Low,Yes,0.15,7.50
S5,S,5,Rural,,200,Medium,Yes,0.25,50.00
T5,T,5,Reservoir,Reservoir,1600,Medium,No,0.25,400.00
U5,U,5,Reservoir,Reservoir,1600,Medium,No,0.25,400.00
V5,V,5,Reservoir,Reservoir,1600,Medium,No,0.25,400.00
W5,W,5,Rural,,200,Medium,Yes,0.25,50.00
X5,X,5,Rural,,200,Medium,Yes,0.25,50.00
Y5,Y,5,Industrial,Steel Works,2400,Very high,No,0.8,1920.0
Z5,Z,5,Industrial,Steel Works,2400,Very high,No,0.8,1920.0
AA5,AA,5,Forest,,100,Very high,No,0.8,80.0
AB5,AB,5,Forest,,100,Very high,No,0.8,80.0
AC5,AC,5,Forest,,100,Very high,No,0.8,80.0
AD5,AD,5,Forest,,100,Very high,No,0.8,80.0
AE5,AE,5,Forest,,100,Very high,No,0.8,80.0
AF5,AF,5,Rural,,200,Very high,No,0.8,160.0
F6,F,6,Forest,,100,High,Yes,0.4,40.0
G6,G,6,River,,0,Water overlay,No,,0
H6,H,6,River,,0,Water overlay,No,,0
I6,I,6,Rural,,200,Very low,No,0.1,20.0
J6,J,6,City,Castle,1600,Very low,No,0.1,160.0
K6,K,6,Rural,,200,Very low,Yes,0.1,20.0
L6,L,6,Rural,,200,Very low,Yes,0.1,20.0
M6,M,6,Rural,,200,Low,Yes,0.15,30.00
N6,N,6,City,University,1600,Low,No,0.15,240.00
O6,O,6,Rural,,200,Low,Yes,0.15,30.00
P6,P,6,Rural,,200,Low,Yes,0.15,30.00
Q6,Q,6,Forest,,100,Low,Yes,0.15,15.00
R6,R,6,Rural,,200,Low,Yes,0.15,30.00
S6,S,6,Rural,,200,Medium,Yes,0.25,50.00
T6,T,6,Industrial,Dam,2400,Medium,No,0.25,600.00
U6,U,6,Industrial,Dam,2400,Medium,No,0.25,600.00
V6,V,6,Industrial,Dam,2400,Medium,No,0.25,600.00
W6,W,6,Rural,,200,Medium,Yes,0.25,50.00
X6,X,6,Rural,,200,Medium,Yes,0.25,50.00
Y6,Y,6,Rural,,200,Very high,No,0.8,160.0
Z6,Z,6,Industrial,Steel Works,2400,Very high,No,0.8,1920.0
AA6,AA,6,Rural,,200,Very high,Yes,0.8,160.0
AB6,AB,6,Forest,,100,Very high,Yes,0.8,80.0
AC6,AC,6,Rural,,200,Very high,Yes,0.8,160.0
AD6,AD,6,Forest,,100,Very high,Yes,0.8,80.0
AE6,AE,6,Forest,,100,Very high,Yes,0.8,80.0
AF6,AF,6,Rural,,200,Very high,No,0.8,160.0
B7,B,7,Rural,,200,High,No,0.4,80.0
C7,C,7,Rural,,200,High,No,0.4,80.0
D7,D,7,Forest,,100,High,No,0.4,40.0
E7,E,7,Rural,,200,High,No,0.4,80.0
F7,F,7,Rural,,200,High,Yes,0.4,80.0
G7,G,7,River,,0,Water overlay,No,,0
H7,H,7,Rural,,200,Very low,Yes,0.1,20.0
I7,I,7,Rural,,200,Very low,No,0.1,20.0
J7,J,7,Rural,,200,Very low,Yes,0.1,20.0
K7,K,7,Forest,,100,Very low,Yes,0.1,10.0
L7,L,7,Forest,,100,Very low,Yes,0.1,10.0
M7,M,7,Rural,,200,Low,Yes,0.15,30.00
N7,N,7,Rural,,200,Low,No,0.15,30.00
O7,O,7,Rural,,200,Low,No,0.15,30.00
P7,P,7,City,Midtown,1600,Low,No,0.15,240.00
Q7,Q,7,City,Midtown,1600,Low,No,0.15,240.00
R7,R,7,Rural,,200,Low,Yes,0.15,30.00
S7,S,7,Rural,,200,Medium,Yes,0.25,50.00
T7,T,7,Rural,,200,Medium,No,0.25,50.00
U7,U,7,River,,0,Water overlay,No,,0
V7,V,7,Rural,,200,Medium,No,0.25,50.00
W7,W,7,Rural,,200,Medium,No,0.25,50.00
X7,X,7,Rural,,200,Medium,No,0.25,50.00
Y7,Y,7,Rural,,200,Very high,No,0.8,160.0
Z7,Z,7,Rural,,200,Very high,Yes,0.8,160.0
AA7,AA,7,Rural,,200,Very high,Yes,0.8,160.0
AB7,AB,7,Mountain,,50,Very high,Yes,0.8,40.0
AC7,AC,7,Mountain,,50,Very high,Yes,0.8,40.0
AD7,AD,7,Forest,,100,Very high,Yes,0.8,80.0
AE7,AE,7,Forest,,100,Very high,Yes,0.8,80.0
A8,A,8,Rural,,200,High,No,0.4,80.0
B8,B,8,Forest,,100,High,No,0.4,40.0
C8,C,8,Rural,,200,High,No,0.4,80.0
D8,D,8,Rural,,200,High,No,0.4,80.0
E8,E,8,Rural,,200,High,No,0.4,80.0
F8,F,8,Rural,,200,High,No,0.4,80.0
G8,G,8,Bridge,Central Bridge,2000,High,No,0.4,800.0
H8,H,8,Rural,,200,Very low,No,0.1,20.0
I8,I,8,Rural,,200,Very low,No,0.1,20.0
J8,J,8,Rural,,200,Very low,Yes,0.1,20.0
K8,K,8,Rural,,200,Very low,Yes,0.1,20.0
L8,L,8,Forest,,100,Very low,Yes,0.1,10.0
M8,M,8,Rural,,200,Low,Yes,0.15,30.00
N8,N,8,Rural,,200,Low,No,0.15,30.00
O8,O,8,City,Midtown,1600,Low,No,0.15,240.00
P8,P,8,City,Midtown,1600,Low,No,0.15,240.00
Q8,Q,8,City,Midtown,1600,Low,No,0.15,240.00
R8,R,8,City,Midtown,1600,Low,No,0.15,240.00
S8,S,8,Rural,,200,Low,No,0.15,30.00
T8,T,8,Rural,,200,Low,No,0.15,30.00
U8,U,8,Bridge,East Bridge,2000,High,No,0.4,800.0
V8,V,8,Bridge,East Bridge,2000,High,No,0.4,800.0
W8,W,8,Rural,,200,High,No,0.4,80.0
X8,X,8,City,East City,1600,High,No,0.4,640.0
Y8,Y,8,City,East City,1600,High,No,0.4,640.0
Z8,Z,8,Rural,,200,High,Yes,0.4,80.0
AA8,AA,8,Rural,,200,High,Yes,0.4,80.0
AB8,AB,8,Mountain,,50,Medium,Yes,0.25,12.50
AC8,AC,8,Mountain,,50,Medium,Yes,0.25,12.50
AD8,AD,8,Mountain,,50,Medium,Yes,0.25,12.50
AE8,AE,8,Rural,,200,Medium,Yes,0.25,50.00
A9,A,9,Rural,,200,High,No,0.4,80.0
B9,B,9,Rural,,200,High,No,0.4,80.0
C9,C,9,Rural,,200,High,No,0.4,80.0
D9,D,9,Industrial,Oil Refinery,2400,High,No,0.4,960.0
E9,E,9,Industrial,Oil Refinery,2400,High,No,0.4,960.0
F9,F,9,Rural,,200,High,No,0.4,80.0
G9,G,9,River,,0,Water overlay,No,,0
H9,H,9,River,,0,Water overlay,No,,0
I9,I,9,Rural,,200,Very low,No,0.1,20.0
J9,J,9,Industrial,Data Centre,2400,Very high,No,0.8,1920.0
K9,K,9,Industrial,Data Centre,2400,Very high,No,0.8,1920.0
L9,L,9,Rural,,200,Very low,Yes,0.1,20.0
M9,M,9,Rural,,200,Low,Yes,0.15,30.00
N9,N,9,Rural,,200,Low,No,0.15,30.00
O9,O,9,City,Midtown,1600,Low,No,0.15,240.00
P9,P,9,City,Midtown,1600,Low,No,0.15,240.00
Q9,Q,9,Rural,,200,Low,No,0.15,30.00
R9,R,9,Rural,,200,Low,No,0.15,30.00
S9,S,9,Rural,,200,Low,No,0.15,30.00
T9,T,9,Rural,,200,Low,No,0.15,30.00
U9,U,9,Rural,,200,Low,No,0.15,30.00
V9,V,9,River,,0,Water overlay,No,,0
W9,W,9,City,East City,1600,High,No,0.4,640.0
X9,X,9,City,East City,1600,High,No,0.4,640.0
Y9,Y,9,City,East City,1600,High,No,0.4,640.0
Z9,Z,9,City,East City,1600,High,No,0.4,640.0
AA9,AA,9,Rural,,200,High,Yes,0.4,80.0
AB9,AB,9,Forest,,100,Medium,Yes,0.25,25.00
AC9,AC,9,Mountain,,50,Medium,Yes,0.25,12.50
AD9,AD,9,Mountain,,50,Medium,Yes,0.25,12.50
A10,A,10,Forest,,100,High,No,0.4,40.0
B10,B,10,Forest,,100,High,No,0.4,40.0
C10,C,10,Forest,,100,High,No,0.4,40.0
D10,D,10,Rural,,200,High,No,0.4,80.0
E10,E,10,Rural,,200,High,No,0.4,80.0
F10,F,10,Rural,,200,High,No,0.4,80.0
G10,G,10,Rural,,200,Low,No,0.15,30.00
H10,H,10,River,,0,Water overlay,No,,0
I10,I,10,River,,0,Water overlay,No,,0
J10,J,10,Rural,,200,Low,No,0.15,30.00
K10,K,10,Rural,,200,Medium,No,0.25,50.00
L10,L,10,Rural,,200,Medium,No,0.25,50.00
M10,M,10,Rural,,200,Medium,No,0.25,50.00
N10,N,10,Rural,,200,Medium,No,0.25,50.00
O10,O,10,Rural,,200,Medium,No,0.25,50.00
P10,P,10,Rural,,200,Medium,No,0.25,50.00
Q10,Q,10,Rural,,200,Medium,No,0.25,50.00
R10,R,10,Forest,,100,Medium,No,0.25,25.00
S10,S,10,Forest,,100,Medium,No,0.25,25.00
T10,T,10,Rural,,200,Medium,No,0.25,50.00
U10,U,10,Forest,,100,Medium,No,0.25,25.00
X10,X,10,City,East City,1600,High,No,0.4,640.0
Y10,Y,10,City,East City,1600,High,No,0.4,640.0
Z10,Z,10,Rural,,200,High,No,0.4,80.0
AA10,AA,10,Rural,,200,High,Yes,0.4,80.0
AB10,AB,10,Forest,,100,Medium,Yes,0.25,25.00
AC10,AC,10,Forest,,100,Medium,Yes,0.25,25.00
AD10,AD,10,Mountain,,50,Medium,Yes,0.25,12.50
A11,A,11,Rural,,200,High,No,0.4,80.0
B11,B,11,Rural,,200,High,No,0.4,80.0
C11,C,11,Airport,Capital Airport,1200,High,No,0.4,480.0
D11,D,11,Airport,Capital Airport,1200,High,No,0.4,480.0
E11,E,11,Airport,Capital Airport,1200,High,No,0.4,480.0
F11,F,11,Rural,,200,High,No,0.4,80.0
G11,G,11,Rural,,200,Low,No,0.15,30.00
H11,H,11,Rural,,200,Low,No,0.15,30.00
I11,I,11,River,,0,Water overlay,No,,0
J11,J,11,Rural,,200,Low,No,0.15,30.00
K11,K,11,Industrial,Power Station,2400,Very high,No,0.8,1920.0
L11,L,11,Rural,,200,Medium,No,0.25,50.00
M11,M,11,Rural,,200,Medium,No,0.25,50.00
N11,N,11,Rural,,200,Medium,No,0.25,50.00
O11,O,11,Industrial,Mine,2400,Medium,No,0.25,600.00
P11,P,11,Industrial,Mine,2400,Medium,No,0.25,600.00
Q11,Q,11,Rural,,200,Medium,No,0.25,50.00
R11,R,11,Forest,,100,Medium,No,0.25,25.00
S11,S,11,Forest,,100,Medium,No,0.25,25.00
T11,T,11,Forest,,100,Medium,No,0.25,25.00
Z11,Z,11,Rural,,200,High,No,0.4,80.0
AA11,AA,11,Forest,,100,High,Yes,0.4,40.0
AB11,AB,11,Forest,,100,Medium,Yes,0.25,25.00
AC11,AC,11,Rural,,200,Medium,Yes,0.25,50.00
AD11,AD,11,Mountain,,50,Medium,Yes,0.25,12.50
A12,A,12,Rural,,200,High,No,0.4,80.0
B12,B,12,Rural,,200,High,No,0.4,80.0
C12,C,12,Rural,,200,High,No,0.4,80.0
D12,D,12,Capital,Capital,3200,High,No,0.4,1280.0
E12,E,12,Capital,Capital,3200,High,No,0.4,1280.0
F12,F,12,Rural,,200,High,No,0.4,80.0
G12,G,12,Rural,,200,Low,No,0.15,30.00
H12,H,12,River,,0,Water overlay,No,,0
I12,I,12,River,,0,Water overlay,No,,0
J12,J,12,Rural,,200,Low,No,0.15,30.00
K12,K,12,Industrial,Power Station,2400,Very high,No,0.8,1920.0
L12,L,12,Industrial,Power Station,2400,Very high,No,0.8,1920.0
M12,M,12,Rural,,200,Medium,No,0.25,50.00
N12,N,12,Rural,,200,Medium,No,0.25,50.00
O12,O,12,Rural,,200,Medium,No,0.25,50.00
P12,P,12,Industrial,Mine,2400,Medium,No,0.25,600.00
Q12,Q,12,Industrial,Mine,2400,Medium,No,0.25,600.00
R12,R,12,Rural,,200,Medium,No,0.25,50.00
S12,S,12,Rural,,200,Medium,No,0.25,50.00
AC12,AC,12,Mountain,,50,Medium,No,0.25,12.50
A13,A,13,Rural,,200,High,No,0.4,80.0
B13,B,13,Rural,,200,High,No,0.4,80.0
C13,C,13,Capital,Capital,3200,High,No,0.4,1280.0
D13,D,13,Capital,Capital,3200,High,No,0.4,1280.0
E13,E,13,Capital,Capital,3200,High,No,0.4,1280.0
F13,F,13,Capital,Capital,3200,High,No,0.4,1280.0
G13,G,13,Bridge,Capital Bridge,2000,High,No,0.4,800.0
H13,H,13,Bridge,Capital Bridge,2000,High,No,0.4,800.0
I13,I,13,Rural,,200,Low,No,0.15,30.00
J13,J,13,Rural,,200,Low,No,0.15,30.00
K13,K,13,Rural,,200,Medium,No,0.25,50.00
L13,L,13,Rural,,200,Medium,No,0.25,50.00
M13,M,13,Rural,,200,Medium,No,0.25,50.00
N13,N,13,Rural,,200,Medium,No,0.25,50.00
O13,O,13,Rural,,200,Medium,No,0.25,50.00
Q13,Q,13,Rural,,200,Medium,No,0.25,50.00
A14,A,14,Rural,,200,High,No,0.4,80.0
B14,B,14,Rural,,200,High,Yes,0.4,80.0
C14,C,14,Capital,Capital,3200,High,No,0.4,1280.0
D14,D,14,Capital,Capital,3200,High,No,0.4,1280.0
E14,E,14,Capital,Capital,3200,High,No,0.4,1280.0
F14,F,14,Rural,,200,High,Yes,0.4,80.0
G14,G,14,River,,0,Water overlay,No,,0
H14,H,14,Rural,,200,Low,No,0.15,30.00
I14,I,14,Rural,,200,Low,No,0.15,30.00
J14,J,14,Forest,,100,Low,No,0.15,15.00
K14,K,14,Forest,,100,Medium,No,0.25,25.00
L14,L,14,Rural,,200,Medium,No,0.25,50.00
C15,C,15,Rural,,200,High,Yes,0.4,80.0
D15,D,15,Capital,Capital,3200,High,No,0.4,1280.0
E15,E,15,Rural,,200,High,Yes,0.4,80.0
F15,F,15,Rural,,200,High,Yes,0.4,80.0
G15,G,15,River,,0,Water overlay,No,,0
H15,H,15,River,,0,Water overlay,No,,0
I15,I,15,Rural,,200,Low,No,0.15,30.00
J15,J,15,Rural,,200,Low,No,0.15,30.00
K15,K,15,Forest,,100,Medium,No,0.25,25.00
D16,D,16,Mountain,,50,High,Yes,0.4,20.0
E16,E,16,Mountain,,50,High,Yes,0.4,20.0
F16,F,16,Mountain,,50,High,Yes,0.4,20.0
G16,G,16,Rural,,200,Low,Yes,0.15,30.00
H16,H,16,River,,0,Water overlay,No,,0
I16,I,16,River,,0,Water overlay,No,,0
J16,J,16,Rural,,200,Low,No,0.15,30.00
"""

# Six equal-weight case-evidence dimensions. Higher grades imply stronger credibility.
reliability=np.exp(np.mean(np.log1p(GRADES),axis=1))
WEIGHTS=reliability/reliability.sum()
CENTRAL=WEIGHTS@P
map_parser=argparse.ArgumentParser(add_help=False)
map_parser.add_argument('--map', choices=['planner','printed'], default='planner')
map_basis=map_parser.parse_known_args()[0].map
CELLS=list(csv.DictReader(io.StringIO(PLANNER_CSV if map_basis=='planner' else REGIONAL_CSV)))
for c in CELLS:
    c['row']=int(c['row']);c['value_m']=float(c['value_m']);c['conditional_loss_m']=float(c['conditional_loss_m'])
LOOK={r['cell']:r for r in CELLS}
columns=[chr(i) for i in range(65,91)]+['A'+chr(i) for i in range(65,71)]
ORDERED=sorted(CELLS,key=lambda c:(-c['conditional_loss_m'],c['row'],columns.index(c['column'])))
B=sum(c['conditional_loss_m'] for c in CELLS)/1000
V=sum(c['value_m'] for c in CELLS)/1000

@dataclass
class Plan:
    name: str
    diplomacy: list
    pass_start: int | None
    pass_terms: str
    sites: list  # Records contain a cell ID, index of the purchase year, and cash/terms.
    def export(self):
        return vars(self).copy()

def no_action(name="No action"):
    return Plan(name, [0]*T, None, "cash", [])

def pass_vectors(start, terms):
    cash, reduction = np.zeros(T), np.zeros(T)
    if start is not None:
        rates = K["pass_reductions"]
        reduction[start:] = [rates[min(i, len(rates)-1)] for i in range(T-start)]
        if terms == "cash":
            cash[start] = K["pass_price_bn"]
        else:
            cash[start:start+3] = K["pass_financed_bn"]/3
    return cash, 1 - reduction

def hard_cash(year, terms):
    cash = np.zeros(T)
    if terms == "cash":
        cash[year] = K["hardening_unit_bn"]
    else:
        cash[year:] = K["hardening_unit_bn"]*(1+K["instalment_fee"])/(T-year)
    return cash

def annual(plan, p=CENTRAL, fiscal_budget=None, oil=False, damage_scale=1.0):
    p = np.asarray(p, dtype=float)
    if p.shape != (T,) or np.any((p<0)|(p>1)):
        raise ValueError("Specify five probabilities in [0,1].")
    d = np.array(plan.diplomacy, dtype=int)
    pass_cash, pass_factor = pass_vectors(plan.pass_start, plan.pass_terms)
    purchased, instalments, avoided = np.zeros(T), np.zeros(T), np.zeros(T)
    for s in plan.sites:
        when, mode = s["year"], s["mode"]
        (purchased if mode == "cash" else instalments)[:] += hard_cash(when, mode)
        avoided[when:] += K["hardening_loss_reduction"]*LOOK[s["cell"]]["conditional_loss_m"]/1000
    dp = K["diplomacy_annual_bn"] * d
    opex = np.zeros(T)  # The selected civil works have no stated annual operating charge.
    cash = dp + pass_cash + purchased + instalments + opex
    risk = p * (1 - d*K["diplomacy_reduction"])
    cond = (B - avoided)*pass_factor*damage_scale
    damage = risk*cond
    budget = (K["annual_budget_bn"] if fiscal_budget is None else fiscal_budget)
    oil_revenue = np.repeat(K["oil_annual_revenue_bn"] if oil else 0., T)
    gap = np.maximum(0, cash-budget-oil_revenue)
    healthcare = np.minimum(K["health_allocation_bn"], gap)
    site_fee = instalments * K["instalment_fee"] / (1 + K["instalment_fee"])
    return dict(year=np.array(YEARS), probability=p, after_diplomacy=risk,
                baseline_damage=p*B*damage_scale, conditional_damage=cond, damage=damage,
                diplomacy_cash=dp, pass_cash=pass_cash, site_upfront=purchased,
                site_instalments=instalments, operating=opex, cash=cash, total=cash+damage,
                core_budget=np.broadcast_to(budget, (T,)).copy(), oil_revenue=oil_revenue,
                healthcare_transfer=healthcare, healthcare_retained=K["health_allocation_bn"]-healthcare,
                site_principal_paid=purchased+instalments-site_fee, site_finance_fee_paid=site_fee,
                unfunded=np.maximum(0,gap-K["health_allocation_bn"]),
                headroom=budget+oil_revenue-cash)
def cost(plan, p=CENTRAL):
    return float(annual(plan, p)["total"].sum())

def optimise(name, paths, cap=1.5, benchmarks=None, allow_sites=True,
             allow_pass=True, allow_dip=True, allow_terms=True, max_spend=None, health_price=0., stability_price=0., core_budget=1.5, site_years=range(T)):
    """Exact MILP in the documented civilian menu. Minimise expected cost or maximum regret.

    Enumerate the single national project's feasible start and financing mode. Group identical
    site values. A single binary per year linearises the joint benefit of diplomacy and hardening.
    """
    paths = np.atleast_2d(np.asarray(paths))
    robust = benchmarks is not None
    if not robust and len(paths)!=1:
        raise ValueError("Multiple paths require per-path regret benchmarks.")
    can = np.broadcast_to(np.asarray(cap, dtype=float), (T,))
    # A unit costing 0.30 cannot earn more than this upper bound in any scenario.
    group = {}
    for cell in ORDERED:
        e = cell["conditional_loss_m"]/1000
        if allow_sites and e > 0 and (stability_price > 0 or e*K["hardening_loss_reduction"]*paths.sum(axis=1).max() >= K["hardening_unit_bn"]-1e-10):
            group.setdefault(e,[]).append(cell["cell"])
    levels = list(group)
    purchase = [(e,t,m) for e in levels for t in site_years for m in
                (("cash","terms") if allow_terms and t<T-1 else ("cash",))]
    n = len(purchase)
    ds, zs, obj = n, n+T, n+2*T
    hs,peak,trough=n+2*T+1,n+3*T+1,n+3*T+2
    nv=trough+1
    eye = np.eye(nv)
    cash = np.zeros((T,nv)); saved = np.zeros((T,nv))
    caps = np.zeros(nv); caps[obj] = np.inf
    for j,(e,t,m) in enumerate(purchase):
        cash[:,j]=hard_cash(t,m)
        saved[t:,j] = K["hardening_loss_reduction"]*e
        caps[j]=len(group[e])
    bound = sum(K["hardening_loss_reduction"]*e*len(ids) for e,ids in group.items())
    cash[:,ds:zs] = np.eye(T)*K["diplomacy_annual_bn"]
    caps[ds:zs]=int(allow_dip);caps[zs:obj]=bound
    caps[hs:peak]=max(can) if health_price else 0.
    caps[peak:]=max(can) if stability_price else 0.
    integrality=np.zeros(nv);integrality[:zs]=1
    static=[]
    def le(matrix, maximum):
        static.append((np.asarray(matrix).reshape(-1,nv),np.atleast_1d(maximum)))
    for e in levels:
        v=np.zeros(nv);v[:n]=[int(g==e) for g,t,m in purchase];le(v,len(group[e]))
    for t in range(T):
        d,z=eye[ds+t],eye[zs+t]
        le(z-saved[t],0);le(z-bound*d,0);le(saved[t]-z+bound*d,bound)
    options=[(None,"cash")]
    if allow_pass:
        options += [(t,m) for t in range(T-K["pass_duration"]+1) for m in ("cash","terms")]
    best=None; best_value=np.inf
    for start,terms in options:
        pc,fac=pass_vectors(start,terms)
        if np.any(pc>can+1e-10):continue
        rows=list(static)+[(cash,can-pc)]
        if health_price or stability_price:
            for t in range(T):
                if health_price:rows.append(((cash[t]-eye[hs+t])[None,:],np.array([np.broadcast_to(core_budget, (T,))[t]-pc[t]])))
                if stability_price:
                    rows.append(((cash[t]-eye[peak])[None,:],np.array([-pc[t]])))
                    rows.append(((eye[trough]-cash[t])[None,:],np.array([pc[t]])))
        if max_spend is not None:
            if pc.sum()>max_spend+1e-9:continue
            rows.append((cash.sum(axis=0,keepdims=True),np.array([max_spend-pc.sum()])))
        for i,p in enumerate(paths):
            q=p*fac
            constant=pc.sum()+B*q.sum()
            co=cash.sum(axis=0)-q@saved
            co[ds:zs]-=K["diplomacy_reduction"]*B*q
            co[zs:obj]+=K["diplomacy_reduction"]*q
            co[hs:peak]=health_price;co[peak]=stability_price;co[trough]=-stability_price
            co[obj]=-1
            reference=benchmarks[i] if robust else 0
            rows.append((co[None,:],np.array([reference-constant])))
        mat=np.vstack([a for a,b in rows]); upper=np.concatenate([b for a,b in rows])
        ans=milp(eye[obj],integrality=integrality,bounds=Bounds(np.zeros(nv),caps),
                 constraints=LinearConstraint(mat,-np.inf,upper),options={"mip_rel_gap":0.0})
        if not ans.success:
            raise RuntimeError(f"Solver failed for {name}: {ans.message}")
        if ans.fun >= best_value-1e-8:continue
        xs=np.rint(ans.x[:n]).astype(int);d=np.rint(ans.x[ds:zs]).astype(int).tolist()
        records=[];used={e:0 for e in levels}
        for amount,(e,t,m) in zip(xs,purchase):
            for cell in group[e][used[e]:used[e]+amount]:
                records.append(dict(cell=cell,year=t,mode=m))
            used[e]+=amount
        plan=Plan(name,d,start,terms,records)
        realised=(max(cost(plan,p)-b for p,b in zip(paths,benchmarks)) if robust else cost(plan,paths[0]))
        actual_cash=annual(plan,paths[0])['cash']
        realised+=health_price*np.maximum(0,actual_cash-core_budget).sum()+stability_price*np.ptp(actual_cash)
        if abs(ans.fun-realised)>1e-6:raise AssertionError((name,ans.fun,realised))
        best,best_value=plan,realised
    return best,best_value


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--map',choices=['planner','printed'],default='planner',help='EWC planner or independent printed-map transcription.')
    ap.add_argument('--pool',choices=['linear','log','equal'],default='linear')
    ap.add_argument('--scale',type=float,default=1.)
    ap.add_argument('--budget',type=float,default=1.5,help='Annual core budget in billions.')
    ap.add_argument('--health-room',type=float,default=0.,help='Additional annual healthcare room, 0 to 1 billion.')
    ap.add_argument('--oil',action='store_true')
    ap.add_argument('--criterion',choices=['expected','worst','regret'],default='expected')
    a=ap.parse_args()
    if not np.isfinite([a.scale,a.budget,a.health_room]).all() or not 0<=a.scale<=2 or not .3<=a.budget<=3 or not 0<=a.health_room<=1:ap.error('Unsupported parameter range')
    methods={'linear':CENTRAL,'log':expit(WEIGHTS@logit(P)),'equal':P.mean(axis=0)}
    p=np.clip(methods[a.pool]*a.scale,0,1)
    cap=a.budget+a.health_room+.35*a.oil
    paths=[p,methods['log'],p*.5,np.minimum(p*1.5,1)]+list(P)
    if a.criterion=='expected':plan,objective=optimise('Expected cost',p,cap=cap)
    else:
        references=[0]*len(paths) if a.criterion=='worst' else [optimise('scenario',path,cap=cap)[1] for path in paths]
        plan,objective=optimise(a.criterion,paths,cap=cap,benchmarks=references)
    fin=annual(plan,p,fiscal_budget=a.budget,oil=a.oil)
    result=dict(map_basis=a.map,stakeholder_weights=dict(zip(SOURCES,WEIGHTS)),annual_probabilities=p,criterion=a.criterion,
                objective_bn=objective,case_cost_bn=sum(fin['total']),baseline_bn=B*sum(p),
                expected_saving_bn=B*sum(p)-sum(fin['total']),annual_payments_bn=fin['cash'],
                remaining_hospital_funds_bn=fin['healthcare_retained'],sites=len(plan.sites),
                selected_regions=[s['cell'] for s in plan.sites],diplomacy_years=[y for y,d in zip(YEARS,plan.diplomacy) if d],
                pass_start=None if plan.pass_start is None else YEARS[plan.pass_start])
    print(json.dumps(result,indent=2,default=lambda x:x.tolist() if isinstance(x,np.ndarray) else x.item()))
if __name__=='__main__':main()
