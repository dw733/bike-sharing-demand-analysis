"""Build a source-controlled Power BI project from the recorded daily-data analysis."""
import argparse
import json
from pathlib import Path
import urllib.parse
import urllib.request
import warnings

ROOT=Path(__file__).resolve().parent
BIKE=ROOT.parent
SCHEMAS="https://developer.microsoft.com/json-schemas/"
REPORT=ROOT/"BikeMaintenance.Report"
MODEL=ROOT/"BikeMaintenance.SemanticModel"

def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")

def schema(name):return SCHEMAS+"fabric/item/report/definition/"+name+"/1.0.0/schema.json"

def projection(table,name,measure=False):
    return {"field":{("Measure" if measure else "Column"):{"Expression":{"SourceRef":{"Entity":table}},"Property":name}},
            "queryRef":table+"."+name,"nativeQueryRef":name,"active":True}

def visual(name,kind,x,y,width,height,roles,title):
    data={"$schema":schema("visualContainer"),"name":name,
          "position":{"x":x,"y":y,"z":0,"height":height,"width":width,"tabOrder":y+x/10000},
          "visual":{"visualType":kind,"query":{"queryState":{role:{"projections":items} for role,items in roles.items()}},
                    "visualContainerObjects":{"title":[{"properties":{"show":{"expr":{"Literal":{"Value":"true"}}},
                                                                       "text":{"expr":{"Literal":{"Value":"'"+title+"'"}}}}}]}}}
    write(REPORT/"definition/pages/maintenance/visuals"/name/"visual.json",data)

def build():
    evidence=json.loads((BIKE/"results/evidence.json").read_text())
    threshold=evidence["low_demand_threshold"]
    source="https://raw.githubusercontent.com/dw733/bike-sharing-demand-analysis/main/data/day.csv"
    m=[
      "let",
      '    Raw = Csv.Document(Web.Contents("'+source+'"), [Delimiter=",", Columns=16, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
      '    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),',
      '    Typed = Table.TransformColumnTypes(Headers, {{"dteday", type date}, {"cnt", Int64.Type}, {"weekday", Int64.Type}, {"mnth", Int64.Type}, {"workingday", Int64.Type}, {"weathersit", Int64.Type}}, "en-US"),',
      '    Renamed = Table.RenameColumns(Typed, {{"dteday","Date"},{"cnt","Rentals"},{"weekday","WeekdayCode"},{"mnth","Month"},{"workingday","WorkingDay"},{"weathersit","WeatherCode"}}),',
      '    WithYear = Table.AddColumn(Renamed, "Year", each Date.Year([Date]), Int64.Type),',
      '    WithWeekday = Table.AddColumn(WithYear, "Weekday", each {"Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"}{[WeekdayCode]}, type text),',
      '    WithWeather = Table.AddColumn(WithWeekday, "Weather", each {"Clear / partly cloudy","Mist / cloudy","Light snow / rain","Heavy weather"}{[WeatherCode]-1}, type text),',
      '    WithLow = Table.AddColumn(WithWeather, "LowerDemandDay", each [Rentals] <= '+str(threshold)+', type logical),',
      '    Selected = Table.SelectColumns(WithLow, {"Date","Year","Month","WeekdayCode","Weekday","WorkingDay","WeatherCode","Weather","Rentals","LowerDemandDay"})',
      "in","    Selected"]
    measures=[
      {"name":"Total rentals","expression":"SUM('RentalDays'[Rentals])","formatString":"#,0"},
      {"name":"Observed days","expression":"COALESCE(COUNTROWS('RentalDays'), 0)","formatString":"#,0"},
      {"name":"Average daily rentals","expression":"DIVIDE([Total rentals], [Observed days])","formatString":"#,0.0"},
      {"name":"Lower-demand days","expression":"COALESCE(CALCULATE(COUNTROWS('RentalDays'), 'RentalDays'[LowerDemandDay] = TRUE()), 0)","formatString":"#,0"},
      {"name":"Training low-demand threshold","expression":str(threshold),"formatString":"#,0.0"}]
    columns=[]
    for name,kind in [("Date","dateTime"),("Year","int64"),("Month","int64"),("WeekdayCode","int64"),("Weekday","string"),
                      ("WorkingDay","int64"),("WeatherCode","int64"),("Weather","string"),("Rentals","int64"),("LowerDemandDay","boolean")]:
        column={"name":name,"dataType":kind,"sourceColumn":name,"summarizeBy":"sum" if name=="Rentals" else "none"}
        if name=="Date":column["formatString"]="yyyy-mm-dd"
        if name=="Weekday":column["sortByColumn"]="WeekdayCode"
        columns.append(column)
    model={"name":"BikeMaintenance","compatibilityLevel":1600,
           "model":{"culture":"en-US","sourceQueryCulture":"en-US","defaultPowerBIDataSourceVersion":"powerBI_V3",
                    "annotations":[{"name":"__PBI_TimeIntelligenceEnabled","value":"0"}],
                    "tables":[{"name":"RentalDays","columns":columns,"measures":measures,
                               "partitions":[{"name":"RentalDays","mode":"import","source":{"type":"m","expression":m}}]}]}}
    write(MODEL/"model.bim",model)
    write(MODEL/"definition.pbism",{"version":"4.0","settings":{"qnaEnabled":False}})
    write(ROOT/"BikeMaintenance.pbip",{"version":"1.0","artifacts":[{"report":{"path":"BikeMaintenance.Report"}}],
                                     "settings":{"enableAutoRecovery":True}})
    write(REPORT/"definition.pbir",{"$schema":SCHEMAS+"fabric/item/report/definitionProperties/2.0.0/schema.json",
                                    "version":"4.0","datasetReference":{"byPath":{"path":"../BikeMaintenance.SemanticModel"}}})
    write(REPORT/"definition/version.json",{"$schema":schema("versionMetadata"),"version":"1.0.0"})
    write(REPORT/"definition/report.json",{"$schema":schema("report"),"layoutOptimization":"None",
                                          "themeCollection":{"baseTheme":{"name":"CY24SU06","reportVersionAtImport":"5.55","type":"SharedResources"}}})
    write(REPORT/"definition/pages/pages.json",{"$schema":schema("pagesMetadata"),"pageOrder":["maintenance"],"activePageName":"maintenance"})
    write(REPORT/"definition/pages/maintenance/page.json",{"$schema":schema("page"),"name":"maintenance",
          "displayName":"Candidate maintenance days · US 2011–2012","displayOption":"FitToPage","width":1280,"height":900})
    for i,measure in enumerate(["Observed days","Total rentals","Average daily rentals","Lower-demand days"]):
        visual("metric_"+str(i),"card",20+i*315,20,300,135,{"Values":[projection("RentalDays",measure,True)]},measure)
    for i,column in enumerate(["Year","Month","Weather","WorkingDay"]):
        visual("filter_"+str(i),"slicer",20+i*315,175,300,140,{"Values":[projection("RentalDays",column)]},column)
    visual("weekday_demand","clusteredColumnChart",20,340,610,510,
           {"Category":[projection("RentalDays","Weekday")],"Y":[projection("RentalDays","Average daily rentals",True)]},
           "Observed average demand by weekday")
    visual("weekday_counts","tableEx",650,340,610,510,
           {"Values":[projection("RentalDays","Weekday"),projection("RentalDays","Observed days",True),
                      projection("RentalDays","Average daily rentals",True),projection("RentalDays","Lower-demand days",True)]},
           "Keep the observation counts visible")
    (ROOT/"RentalDays.m").write_text("\n".join(m)+"\n")
    (ROOT/"Measures.dax").write_text("\n\n".join(x["name"]+" = "+x["expression"] for x in measures)+"\n")
    return 10

def validate():
    import jsonschema
    cache=ROOT/".schema-cache";cache.mkdir(exist_ok=True)
    downloaded={}
    def retrieve(url):
        url=urllib.parse.urldefrag(url)[0]
        if url in downloaded:return downloaded[url]
        path=urllib.parse.urlparse(url).path.removeprefix("/json-schemas/")
        target=cache/path
        if target.exists():data=json.loads(target.read_text())
        else:
            raw="https://raw.githubusercontent.com/microsoft/json-schemas/main/"+path
            data=json.load(urllib.request.urlopen(raw,timeout=30));target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(data))
        downloaded[url]=data;return data
    checked=0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",DeprecationWarning)
        for path in REPORT.rglob("*.json"):
            data=json.loads(path.read_text())
            if "$schema" not in data:continue
            s=retrieve(data["$schema"]);resolver=jsonschema.RefResolver(base_uri=data["$schema"],referrer=s,handlers={"https":retrieve})
            jsonschema.Draft7Validator(s,resolver=resolver).validate(data);checked+=1
        p=REPORT/"definition.pbir";data=json.loads(p.read_text());s=retrieve(data["$schema"])
        jsonschema.Draft7Validator(s,resolver=jsonschema.RefResolver(base_uri=data["$schema"],referrer=s,handlers={"https":retrieve})).validate(data);checked+=1
    model=json.loads((MODEL/"model.bim").read_text())
    table=model["model"]["tables"][0];columns={x["name"] for x in table["columns"]};measures={x["name"] for x in table["measures"]}
    for path in (REPORT/"definition/pages").rglob("visual.json"):
        data=json.loads(path.read_text())
        for role in data["visual"]["query"]["queryState"].values():
            for item in role["projections"]:
                field=item["field"];kind=next(iter(field));assert field[kind]["Property"] in (measures if kind=="Measure" else columns)
    assert (REPORT/"../BikeMaintenance.SemanticModel/model.bim").resolve().exists()
    result={"schema_checked_files":checked,"visual_field_bindings":"passed","data_refresh":"Not executed in Power BI Desktop",
            "native_open":"Not executed in Power BI Desktop","format":"PBIP + PBIR + TMSL",
            "note":"Schema validation does not verify native rendering, Power Query execution or DAX evaluation."}
    write(ROOT/"validation.json",result);print(json.dumps(result,indent=2));return result

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--validate",action="store_true");args=parser.parse_args()
    build()
    if args.validate:validate()
