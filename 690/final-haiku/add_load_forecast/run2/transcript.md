# Transcript

*Show current HAEO integration page*
```
$ ./browse look
```

```
Page: /config/integrations/integration/haeo
- generic [ref=f2e4]:
  - complementary [ref=f2e5]:
    - generic [ref=f2e7]:
      - generic [ref=f2e8]:
        - generic "Sidebar toggle" [ref=f2e10]:
          - button "Sidebar toggle" [ref=f2e11] [cursor=pointer]
        - generic [ref=f2e14]: Home Assistant
      - generic [ref=f2e15]:
        - generic [ref=f2e17]:
          - generic:
            - listitem [ref=f2e19] [cursor=pointer]:
... (312 more lines in actions.jsonl)
```


The hub 'Home' exists with Grid, Inverter, Solar, Battery, and Switchboard. There is no Load part yet, so I'll start by adding one.

*Click the Load button to add a load element*
```
$ ./browse click f2e108
```

```
Clicked f2e108.

Page: /config/integrations/integration/haeo
- alertdialog "Load configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Load configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (44 more lines in actions.jsonl)
```


The Load form is open with the Switchboard connection selected, which fits a household load on the AC side. I'll rename it to "Household" and look for the Sigenergy consumed power forecast.

*Set load name to Household*
```
$ ./browse type f2e445 Household
```

*Open the forecast entity picker*
```
$ ./browse click f2e487
```

```
Typed into f2e445.

Page: /config/integrations/integration/haeo
- alertdialog "Load configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Load configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (44 more lines in actions.jsonl)
```

```
Clicked f2e487.

Page: /config/integrations/integration/haeo
- alertdialog "Load configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Load configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (247 more lines in actions.jsonl)
```


The Sigen consumed power forecast sensor (sensor.sigen_plant_consumed_power_forecast) is in the list. I'll select it.

*Select Sigen Plant Consumed Power Forecast sensor*
```
$ ./browse click f2e639
```

```
Clicked f2e639.

Page: /config/integrations/integration/haeo
- alertdialog "Load configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Load configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (55 more lines in actions.jsonl)
```


The forecast sensor is now in the Forecast list, and the field accepts multiple entities. I'll add the current consumed power sensor to the same list so HAEO has the live reading alongside the forecast.

*Search forecast picker for consumed power sensors*
```
$ ./browse type f2e487 "Sigen Plant Consumed Power"
```

```
Typed into f2e487.

Page: /config/integrations/integration/haeo
- alertdialog "Load configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Load configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (59 more lines in actions.jsonl)
```

*Select Sigen Plant Consumed Power current sensor*
```
$ ./browse click f2e822
```

```
Clicked f2e822.

Page: /config/integrations/integration/haeo
- alertdialog "Load configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Load configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (62 more lines in actions.jsonl)
```


Both sensors are in the Forecast list, and the combined preview shows now 0.501 kW. I'll submit the form.

*Submit the load configuration*
```
$ ./browse click f2e496
```

```
Clicked f2e496.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e847]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Success" [ref=f2e848]
    - generic [ref=f2e849]:
      - paragraph [ref=f2e851]: Created configuration for Household.
... (1 more lines in actions.jsonl)
```

*Click Finish on success dialog*
```
$ ./browse click f2e854
```

```
Clicked f2e854.

Page: /config/integrations/integration/haeo
- generic [ref=f2e4]:
  - complementary [ref=f2e5]:
    - generic [ref=f2e7]:
      - generic [ref=f2e8]:
        - generic "Sidebar toggle" [ref=f2e10]:
          - button "Sidebar toggle" [ref=f2e11] [cursor=pointer]
        - generic [ref=f2e14]: Home Assistant
      - generic [ref=f2e15]:
        - generic [ref=f2e17]:
... (352 more lines in actions.jsonl)
```

*Finish with summary of added household load*
```
$ ./browse done "Added a Load element named 'Household' to the Home hub, connected to the Switchboard (AC). Its Forecast list has two entities: sensor.sigen_plant_consumed_power_forecast (Sigen Plant Consumed Power Forecast) and sensor.sigen_plant_consumed_power (current consumed power). The form's combined preview shows now 0.501 kW. The Household load device now appears under Home with 12 entities; Shedding was left at its default."
```

```
Recorded. You can stop now.
```

I added a Load element named "Household" to the Home hub. It is connected to the Switchboard (AC) and uses both consumed power sensors as its forecast:

- sensor.sigen_plant_consumed_power_forecast (Sigen Plant Consumed Power Forecast)
- sensor.sigen_plant_consumed_power (current consumed power)

The form's preview showed the combined value as now 0.501 kW, then 0 to 1.66 kW over the next 168 hours. After submitting, the success dialog said "Created configuration for Household," and the Household load device appears under Home with 12 entities.

Points where I hesitated or was unsure:

- **Connection choice:** The form defaults to Switchboard, and I kept that. I took the household load to sit on the AC side, but I did not check the actual wiring.
- **Current sensor placement:** The form had no separate field for a current value. I added the current consumed power sensor to the same Forecast list as the forecast sensor, because that was the only place it fit. The form combined them, so I believe this is the intended use, but I could not confirm it from the interface.
- **Shedding:** I left Shedding at its default and did not configure it, since you did not mention it.
- **Load name:** I named it "Household" myself; you did not specify a name.
- **Mistake:** I typed the search text into the forecast picker before selecting the sensor, which was unnecessary. It did not cause a problem, and the final list is correct.

