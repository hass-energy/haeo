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

*Click Solar button to add a solar element*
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


The panels feed the inverter, so "Inverter, DC" is the right connection. Next I'll open the forecast picker to see which Forecast.Solar sensors are offered.

*Open forecast entity picker*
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


The list includes Sigen sensors as well as the Forecast.Solar ones, so "Add all 38" would be wrong. I'll filter the search to the Forecast.Solar sensors first.

*Filter forecast picker to energy_production sensors*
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


The filter gives exactly 32 sensors: eight Forecast.Solar sensors for each of the four directions. "Add all 32" is the right choice.

*Click Add all 32 forecast sensors*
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


All 32 Forecast.Solar sensors are in the list. Curtailment is an optional section I have no reason to change, so I'll submit.

*Submit solar configuration*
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

*Click Finish on success dialog*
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

*Finish with summary of the solar setup*
```
$ ./browse done "Added a Solar element named 'Solar' to the Home HAEO hub, connected to the Inverter as DC (panels feed the inverter). Its forecast is the 32 Forecast.Solar sensors (today, tomorrow, day after tomorrow, and days 3-7 for each of East, North, South and West). Curtailment was left at its default. The Solar device now shows 4 entities and the hub has 7 devices."
```

```
Recorded. You can stop now.
```

I added the solar to HAEO as a "Solar" element on the Home hub, connected to the Inverter as DC. The success dialog said "Created configuration for Solar", and the Solar device now appears under Home with 4 entities.

The forecast uses all 32 Forecast.Solar energy-production sensors: today, tomorrow, the day after tomorrow, and days 3–7 for each of East, North, South and West.

Points where I hesitated or was unsure:

- **Connection type:** I chose "Inverter, DC" over "Switchboard, AC" because you said the panels feed the inverter. I did not check the inverter's wiring.
- **Sensor selection:** The picker's "Add all 38" option would also have added six Sigen sensors (consumed power, PV power, and similar), so I typed "energy_production" to filter the list first. The filtered "Add all 32" then selected only the Forecast.Solar sensors.
- **Curtailment:** I left it at the default because you didn't mention it and I didn't know what it would change.
- **Sensor names:** The South sensors are labelled "solar prediction forecast" while the others say "solar production forecast". They have the same `energy_production` naming and the same description, so I treated them as the same kind of sensor.
- **Mistake:** I clicked the sidebar's "Solar" button to open the add flow and did not check which one was the right entry point. It opened the correct HAEO Solar configuration dialog, so this caused no problem.

