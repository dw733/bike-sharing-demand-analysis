"""Reproduce daily demand metrics and a time-ordered baseline comparison."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error,root_mean_squared_error
ROOT=Path(__file__).resolve().parent
from reporting import write_report

WEATHER={1:"Clear / partly cloudy",2:"Mist / cloudy",3:"Light snow / rain",4:"Heavy weather"}
WEEKDAYS=["Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"]

def read_data(path):
    frame=pd.read_csv(path,parse_dates=["dteday"]).sort_values("dteday").reset_index(drop=True)
    needed={"dteday","cnt","casual","registered","weekday","mnth","weathersit","workingday"}
    if not needed<=set(frame):raise ValueError("Missing daily UCI columns.")
    if frame.dteday.duplicated().any():raise ValueError("Each date must occur once.")
    if frame[list(needed)].isna().any().any():raise ValueError("Required observations cannot be missing.")
    if not frame.cnt.eq(frame.casual+frame.registered).all():raise ValueError("Total rentals do not reconcile with rider counts.")
    if not frame.cnt.ge(0).all():raise ValueError("Rental counts must be non-negative.")
    return frame

def calendar_predict(training,test,seasonal=True):
    fallback=training.groupby("weekday").cnt.mean()
    seasonal_mean=training.groupby(["mnth","weekday"]).cnt.mean()
    return np.array([float(seasonal_mean.get((r.mnth,r.weekday),fallback.get(r.weekday,training.cnt.mean()))) if seasonal
                     else float(fallback.get(r.weekday,training.cnt.mean())) for r in test.itertuples()])

def run():
    path=ROOT/"data/day.csv";frame=read_data(path)
    first=frame.loc[frame.dteday.dt.year.eq(2011)]
    training=first.iloc[:-60];selection=first.iloc[-60:]
    candidate={}
    for name,seasonal in [("Weekday mean",False),("Month + weekday mean",True)]:
        p=calendar_predict(training,selection,seasonal)
        candidate[name]={"name":name,"selection_mae":float(mean_absolute_error(selection.cnt,p))}
    selected=min(candidate,key=lambda name:candidate[name]["selection_mae"])
    test=frame.loc[frame.dteday.dt.year.eq(2012)].copy()
    history=frame.set_index("dteday").cnt
    lag=history.reindex(test.dteday-pd.Timedelta(days=7)).to_numpy()
    if not np.isfinite(lag).all():raise ValueError("Previous-week baseline requires all seven-day lag observations.")
    predictions={name:calendar_predict(first,test,name=="Month + weekday mean") for name in candidate}
    predictions["Previous week"]=lag
    models=[]
    for name,p in predictions.items():
        models.append({"model":name,"selected_calendar":name==selected,
                       "selection_mae":candidate[name]["selection_mae"] if name in candidate else None,
                       "test_mae":float(mean_absolute_error(test.cnt,p)),
                       "test_rmse":float(root_mean_squared_error(test.cnt,p))})
    threshold=float(np.quantile(first.cnt,.25))
    days=[{"date":r.dteday.strftime("%Y-%m-%d"),"year":r.dteday.year,"month":int(r.mnth),"weekday":int(r.weekday),
           "working_day":int(r.workingday),"weather_code":int(r.weathersit),"weather":WEATHER[int(r.weathersit)],
           "rentals":int(r.cnt)} for r in frame.itertuples()]
    result={"source":{"name":"UCI Bike Sharing / Capital Bikeshare daily data, 2011–2012",
                      "url":"https://archive.ics.uci.edu/dataset/275/bike-sharing-dataset",
                      "sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"license":"CC BY 4.0",
                      "attribution":"Fanaee-T, H. (2013). Bike Sharing. UCI Machine Learning Repository. https://doi.org/10.24432/C5W894"},
            "rows":len(frame),"daily_rentals":int(frame.cnt.sum()),"selected_calendar":selected,"models":models,
            "split":{"training":len(training),"selection":len(selection),"final_fit":len(first),"test":len(test),
                     "selection_start":selection.dteday.min().strftime("%Y-%m-%d"),"test_start":"2012-01-01"},
            "low_demand_threshold":threshold,"days":days,
            "test_predictions":[{"date":r.dteday.strftime("%Y-%m-%d"),"actual":int(r.cnt),
                                 "calendar":float(predictions[selected][i]),"previous_week":int(lag[i])} for i,r in enumerate(test.itertuples())],
            "limits":["Daily data can suggest candidate maintenance days; it cannot identify within-day maintenance windows.",
                      "This historical US system is not Durham Region data.",
                      "Weather views describe associations, not causal effects or a known-ahead weather forecast.",
                      "Previous-week prediction is a rolling next-day benchmark using earlier observed demand.",
                      "Casual and registered counts sum to the target and are excluded from forecasting features."]}
    out=ROOT/"results";out.mkdir(exist_ok=True);(out/"evidence.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    render(result);print(json.dumps({"rows":len(frame),"selected_calendar":selected,"models":models},indent=2));return result

def render(result):
    body="""<p class="notice">Capital Bikeshare, United States, 2011–2012. Use observed lower-demand days to explore maintenance scheduling questions; this is not a Durham service forecast.</p>
    <section class="panel"><h2>Find a candidate day</h2><div class="toolbar"><label>Year <select id="year"><option value="">All years</option><option>2011</option><option>2012</option></select></label>
    <label>Month <select id="month"><option value="">All months</option></select></label><label>Weather <select id="weather"><option value="">All weather</option></select></label>
    <label>Day type <select id="work"><option value="">All days</option><option value="1">Working day</option><option value="0">Weekend / holiday</option></select></label><button class="secondary" id="reset">Reset filters</button></div>
    <p id="filterNote" class="notice" role="status"></p><div id="days"></div></section>
    <section class="panel"><h2>Simple forecasts deserve a fair comparison</h2><div id="models"></div><p>Calendar model selection uses the last 60 days of 2011. Calendar means are then fitted on all 2011 data. The final comparison covers all 366 days of 2012. Actual weather and rider-type totals are not forecast inputs.</p></section>
    <section class="panel"><h2>Check the denominators</h2><div id="method"></div><ul id="limits"></ul></section>"""
    script="""
    const names=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
    document.getElementById('month').innerHTML+=Array.from({length:12},(_,i)=>'<option>'+(i+1)+'</option>').join('');
    document.getElementById('weather').innerHTML+=[...new Set(D.days.map(d=>d.weather))].map(s=>'<option>'+E(s)+'</option>').join('');
    function filter(){const values=['year','month','weather','work'].map(id=>document.getElementById(id).value);
    const rows=D.days.filter(d=>(!values[0]||d.year===Number(values[0]))&&(!values[1]||d.month===Number(values[1]))&&(!values[2]||d.weather===values[2])&&(!values[3]||d.working_day===Number(values[3])));
    const sum=rows.reduce((n,r)=>n+r.rentals,0),low=rows.filter(r=>r.rentals<=D.low_demand_threshold).length;
    cards([['Observed days',rows.length,'Current filter denominator'],['Total rentals',N(sum,0),'Sum across selected days'],['Average per day',rows.length?N(sum/rows.length,1):'No days','Total / observed days'],['Lower-demand days',low,'At or below training 25th percentile']]);
    document.getElementById('filterNote').textContent=rows.length<5?'Fewer than five days match. Treat this view as sparse evidence.':rows.length+' observed days. Compare counts before interpreting the means.';
    const grouped=names.map((name,i)=>{const a=rows.filter(r=>r.weekday===i),s=a.reduce((n,r)=>n+r.rentals,0);return [name,a.length,a.length?N(s/a.length,1):'No days',a.filter(r=>r.rentals<=D.low_demand_threshold).length];});
    table('days',['Weekday','Observed days','Mean rentals / day','Lower-demand days'],grouped);}
    for(const id of ['year','month','weather','work'])document.getElementById(id).addEventListener('change',filter);
    document.getElementById('reset').addEventListener('click',()=>{for(const id of ['year','month','weather','work'])document.getElementById(id).value='';filter();});filter();
    table('models',['Baseline','Selection MAE','2012 MAE','2012 RMSE'],D.models.map(r=>[r.model+(r.selected_calendar?' · selected calendar':''),r.selection_mae==null?'Not tuned':N(r.selection_mae),N(r.test_mae),N(r.test_rmse)]));
    table('method',['Definition','Value'],[['Observed days','Count of unique observed dates in the current filter'],['Average rentals / day','SUM(cnt) / COUNTROWS(filtered daily records)'],['Lower-demand threshold',N(D.low_demand_threshold)+' rentals, fixed from 2011'],['Source SHA-256',D.source.sha256]]);
    document.getElementById('limits').innerHTML=D.limits.map(x=>'<li>'+E(x)+'</li>').join('');
    """
    write_report(ROOT/"maintenance.html","Choose the day with the evidence in view.",
                 "A reproducible bike-demand screen with visible filters, sample sizes and time-ordered baselines.",result,body,script)

if __name__=="__main__":run()
