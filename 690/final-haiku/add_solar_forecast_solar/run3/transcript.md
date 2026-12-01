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


*Click the Solar button to add a solar element*
```
$ ./browse click f2e114
```

```
Clicked f2e114.

Page: /config/integrations/integration/haeo
- alertdialog "Solar configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Solar configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (39 more lines in actions.jsonl)
```


The solar panels feed the inverter directly, so the default "Inverter, DC" connection is right. Next I'll find the Forecast.Solar sensors.

*Open the forecast entity picker*
```
$ ./browse click f2e485
```

```
Clicked f2e485.

Page: /config/integrations/integration/haeo
- alertdialog "Solar configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Solar configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (242 more lines in actions.jsonl)
```


There are 32 Forecast.Solar sensors (4 directions × 8 days: today, tomorrow, day after tomorrow, and 3–7 days out). "Add all 38" would also pull in Sigen sensors, so I'll add the Forecast.Solar ones individually. I'll filter the list first.

*Filter the forecast picker to energy production sensors*
```
$ ./browse type f2e485 "energy_production"
```

```
Typed into f2e485.

Page: /config/integrations/integration/haeo
- alertdialog "Solar configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Solar configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (202 more lines in actions.jsonl)
```


The filter now shows "Add all 32", which matches exactly the 32 Forecast.Solar energy production sensors (4 directions × 8 days). Sigen sensors don't match, so I'll add these.

*Add all 32 Forecast.Solar energy production sensors*
```
$ ./browse click f2e799
```

```
Clicked f2e799.

Page: /config/integrations/integration/haeo
- alertdialog "Solar configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Solar configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (205 more lines in actions.jsonl)
```


All 32 Forecast.Solar sensors are now selected, and the chart shows the combined forecast. I'll leave Curtailment at its default and submit.

*Submit the solar configuration*
```
$ ./browse click f2e494
```

```
Clicked f2e494.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e1125]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Success" [ref=f2e1126]
    - generic [ref=f2e1127]:
      - paragraph [ref=f2e1129]: Created configuration for Solar.
... (1 more lines in actions.jsonl)
```

*Click Finish on the success dialog*
```
$ ./browse click f2e1132
```

```
Clicked f2e1132.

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

*Report that the solar element was added*
```
$ ./browse done "Added a Solar element named 'Solar' to the Home hub, connected to the Inverter (DC), using all 32 Forecast.Solar energy production sensors (east, north, south and west; today, tomorrow, day after tomorrow, and 3-7 days from now). The Solar device now shows 4 entities and the Home hub shows 60 entities. Curtailment was left at its default."
```

```
Recorded. You can stop now.
```

I added a Solar element to the Home hub named "Solar", using all 32 Forecast.Solar energy production sensors. The Solar device now shows 4 entities, and the Home hub went from 56 to 60 entities.

- **Connection:** Inverter, DC, since the panels feed the inverter directly.
- **Forecast:** The 32 sensors are the east, north, south and west energy production sensors for today, tomorrow, the day after tomorrow, and 3 to 7 days out.
- **Curtailment:** Left at its default.

I did not check the solar forecast values on the Solar device itself after saving.

Points where I hesitated or might have gone wrong:

- **"Add all 38" option:** The unfiltered picker offered "Add all 38", which would have included Sigen inverter sensors. I typed "energy_production" to filter the list, which showed "Add all 32", and used that instead.
- **Connection choice:** I was unsure whether "Inverter, DC" or "Switchboard, AC" was right. I chose Inverter because your panels feed the inverter, which is the setup the form describes for DC solar.
- **Sensor names:** The sensor names are slightly inconsistent. The south sensors say "solar prediction forecast" while the others say "solar production forecast". Both are Forecast.Solar energy sensors, so I included all of them.
- **Curtailment:** I did not configure it. I assumed the default is acceptable since you did not mention curtailment.

