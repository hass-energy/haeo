# Transcript

*Show current page accessibility tree*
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


The integration page has a "Solar" button, so I'll start adding a solar element to the Home hub.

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


The solar form defaults to connecting through the Inverter (DC), which matches "feeds into your inverter", so I'll keep that. Next I'll find the Forecast.Solar sensors in the forecast picker.

*Open the forecast entity picker*
```
$ ./browse click f2e485
```

*Search the forecast picker for Forecast.Solar sensors*
```
$ ./browse type f2e485 forecast_solar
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
... (39 more lines in actions.jsonl)
```


The search box is still showing "forecast_solar", and the list appears to show every entity rather than filtering. The Forecast.Solar sensors are the 32 `energy_production_*` entries (today, tomorrow and d2 to d7 for each of east, north, south and west). I'll not use "Add all 38" because it would include the Sigen sensors. I'll filter on `energy_production` to narrow the list.

*Filter the forecast picker by energy_production*
```
$ ./browse type f2e485 energy_production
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


The filter shows "Add all 32", which matches the 4 directions × 8 days (today, tomorrow, d2 to d7) of Forecast.Solar sensors, so I'll use it.

*Click Add all 32 to add the Forecast.Solar sensors*
```
$ ./browse click f2e801
```

```
Clicked f2e801.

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


All 32 Forecast.Solar sensors are now listed in the Forecast field. Curtailment is optional and I have no reason to change it, so I'll submit.

*Submit the solar configuration*
```
$ ./browse click f2e494
```

```
Clicked f2e494.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e1383]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Success" [ref=f2e1384]
    - generic [ref=f2e1385]:
      - paragraph [ref=f2e1387]: Created configuration for Solar.
... (1 more lines in actions.jsonl)
```

*Click Finish on the success dialog*
```
$ ./browse click f2e1390
```

```
Clicked f2e1390.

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

I added the solar to HAEO's Home hub using all 32 Forecast.Solar sensors, and the Home hub now lists a Solar device with 4 entities.

- **Name:** Solar (the default).
- **Connection:** Inverter, DC (the default). You said the panels feed into your inverter, so I kept this rather than Switchboard, AC.
- **Forecast:** all 32 `energy_production_*` sensors: today, tomorrow, day after tomorrow, and 3 to 7 days from now, for each of east, north, south and west. I used "Add all 32" after filtering, which left out the Sigen sensors.
- **Curtailment:** left at its default.

I did not check the forecast values after saving.

Places where I hesitated or might have gone wrong:
- **Connection type:** I chose the default "Inverter, DC" because you said the panels feed the inverter. If your panels are actually AC-coupled to the switchboard, this should be Switchboard, AC instead. I did not verify which applies to your system.
- **Sensor selection:** I treated the 32 `energy_production_*` sensors as the Forecast.Solar set. The picker showed them as "Estimated energy production" entries, and the count matches four directions × eight days. I did not confirm this against the Forecast.Solar integration itself.
- **Search box:** my first search ("forecast_solar") did not filter the list, so I searched "energy_production" instead. That is the only reason I found the right set.
- **Entity count:** the Home hub went from 56 to 60 entities. The Solar device accounts for 4 entities, which is consistent with the Solar sub-entries; I did not inspect them further.

