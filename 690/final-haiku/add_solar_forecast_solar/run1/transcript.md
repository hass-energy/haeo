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

*Click the Solar add button*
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


The panels feed the inverter, so the DC connection under Inverter is the right choice. Next I'll open the forecast entity picker to see which Forecast.Solar sensors are available.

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


The picker lists 38 candidates, including Sigen entities that aren't solar forecasts. I'll filter by "energy_production" so I only pick the Forecast.Solar sensors.

*Filter forecast picker to energy production sensors*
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


The filter shows exactly 32 energy production sensors: 8 per direction for East, North, South and West. That matches the four Forecast.Solar directions, so I'll use "Add all 32".

*Add all 32 filtered forecast sensors*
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


All 32 Forecast.Solar sensors are now in the list, and the preview shows a combined forecast. I'll submit.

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

I added the solar to HAEO as a new "Solar" part on your Home hub, connected to the inverter on the DC side, with all 32 Forecast.Solar sensors as its forecast. The Solar device now appears under Home, and the hub went from 6 to 7 devices.

- **Connection:** Your panels feed the inverter, so I picked "Inverter, DC" rather than "Switchboard, AC".
- **Forecast sensors:** The picker offered 38 entities, but six were Sigen plant sensors and not solar forecasts. I filtered on "energy_production" and added the 32 that remained: today, tomorrow, day after tomorrow and days 3–7 for each of East, North, South and West. The preview after adding them shows a combined forecast of 0 kW now, rising to 17.9 kW over 168 hours.
- **Not checked:** I didn't confirm that the forecast values are sensible, and I didn't look at the optional Curtailment section, which I left at its default.

Points where I hesitated or was unsure:
- **Connection choice:** Inverter DC was my inference from the layout you described. If the panels actually sit on the AC side of the inverter, the connection would need changing.
- **Sensor filter:** I relied on the "energy_production" text in the sensor IDs to pick the Forecast.Solar sensors. The South sensors are labelled "solar prediction forecast" rather than "solar production forecast", but they share the same ID pattern, so I kept them.
- **Solar name:** I kept the default name "Solar" without thinking about whether a different name would suit your setup better.
- **Entity count:** After submitting, the hub's entity count went from 56 to 60 rather than to a count that reflects the 32 sensors, so the solar is presumably linked through those 32 sensors rather than through its own new entities. I didn't check this further.

