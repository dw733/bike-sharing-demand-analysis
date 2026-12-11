let
    Raw = Csv.Document(Web.Contents("https://raw.githubusercontent.com/dw733/bike-sharing-demand-analysis/main/data/day.csv"), [Delimiter=",", Columns=16, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"dteday", type date}, {"cnt", Int64.Type}, {"weekday", Int64.Type}, {"mnth", Int64.Type}, {"workingday", Int64.Type}, {"weathersit", Int64.Type}}, "en-US"),
    Renamed = Table.RenameColumns(Typed, {{"dteday","Date"},{"cnt","Rentals"},{"weekday","WeekdayCode"},{"mnth","Month"},{"workingday","WorkingDay"},{"weathersit","WeatherCode"}}),
    WithYear = Table.AddColumn(Renamed, "Year", each Date.Year([Date]), Int64.Type),
    WithWeekday = Table.AddColumn(WithYear, "Weekday", each {"Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"}{[WeekdayCode]}, type text),
    WithWeather = Table.AddColumn(WithWeekday, "Weather", each {"Clear / partly cloudy","Mist / cloudy","Light snow / rain","Heavy weather"}{[WeatherCode]-1}, type text),
    WithLow = Table.AddColumn(WithWeather, "LowerDemandDay", each [Rentals] <= 2132.0, type logical),
    Selected = Table.SelectColumns(WithLow, {"Date","Year","Month","WeekdayCode","Weekday","WorkingDay","WeatherCode","Weather","Rentals","LowerDemandDay"})
in
    Selected
