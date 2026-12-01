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


*Click Load to add a load element*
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


*Set load name to Household*
```
$ ./browse type f2e445 Household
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

Now I'll look for the forecast sensor in the Forecast picker.

*Open the Forecast entity picker*
```
$ ./browse click f2e487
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


The forecast field accepts several sensors and combines them, so I'll add the current consumed power sensor alongside the forecast.

*Search for the current consumed power sensor*
```
$ ./browse type f2e487 sigen_plant_consumed_power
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


Both sensors are in the Forecast field, and the combined preview shows the current 0.501 kW. The Switchboard (AC) connection is already selected, which fits a household load. Submitting.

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

*Report completion of the household load setup*
```
$ ./browse done "Added a Load named 'Household' to the Home HAEO hub on the Switchboard (AC) connection. Its forecast is set to two sensors: sensor.sigen_plant_consumed_power_forecast and the current sensor sensor.sigen_plant_consumed_power (0.501 kW now). The Household device now appears under Home with 12 entities, and the hub shows 7 devices and 61 entities."
```

```
Recorded. You can stop now.
```

I added a Load named "Household" to your Home HAEO hub. It uses the Sigen consumed power forecast and the current consumed power sensor together.

- **Connection:** Switchboard (AC), which was already selected by default. A household load sits on the AC side, so I kept it.
- **Forecast:** `sensor.sigen_plant_consumed_power_forecast` and `sensor.sigen_plant_consumed_power`. The current sensor reads 0.501 kW, and the combined preview runs from 0.501 kW now to about 1.66 kW over 168 hours.
- **Result:** The Household device appears under Home with 12 entities. The hub now shows 7 devices and 61 entities, up from 6 and 49.

I didn't open the Household device afterwards to confirm each entity's state. The success dialog and the new device listing were my check.

Where I hesitated or was unsure:
- The form had only one "Forecast" field, and the Forecast field's help text doesn't say what happens when more than one sensor is added. I assumed HAEO combines them, based on the "Combined" preview. The preview only shows the combined forecast, so I can't be certain that's what HAEO will use.
- I named the load "Household" instead of the default "Load". That was my choice, not something you asked for.
- I didn't configure Shedding, which was optional and which I left alone.
- I didn't add any other sensors to the load, such as a separate current-power input. The form didn't offer one, so I used the forecast field for the current sensor too.

