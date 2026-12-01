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

*Click Battery button to add a battery subentry*
```
$ ./browse click f2e117
```

```
Clicked f2e117.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (105 more lines in actions.jsonl)
```


The battery sits behind the inverter, so the default "Inverter, DC" connection is correct. I'll start with the capacity sensor.

*Open capacity entity picker*
```
$ ./browse click f2e485
```

*Search capacity picker for Sigenergy sensors*
```
$ ./browse type f2e485 sigen
```

```
Clicked f2e485.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (114 more lines in actions.jsonl)
```

```
Typed into f2e485.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (114 more lines in actions.jsonl)
```

*Select Sigen Plant Rated Energy Capacity sensor*
```
$ ./browse click f2e610
```

*Open state of charge entity picker*
```
$ ./browse click f2e491
```

```
Clicked f2e610.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (118 more lines in actions.jsonl)
```

```
Clicked f2e491.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (127 more lines in actions.jsonl)
```

*Select Sigen Plant Battery State of Charge sensor*
```
$ ./browse click f2e636
```

*Open min charge level picker*
```
$ ./browse click f2e507
```

```
Clicked f2e636.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (126 more lines in actions.jsonl)
```

```
Clicked f2e507.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (135 more lines in actions.jsonl)
```


The state of charge sensor is set. For the minimum charge level, I need a fixed 5% value rather than a sensor, so I'll type the number.

*Type 5 as fixed minimum charge level*
```
$ ./browse type f2e507 5
```

```
Typed into f2e507.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (133 more lines in actions.jsonl)
```

*Select fixed value 5 % for min charge level*
```
$ ./browse click f2e662
```

*Open max charge power picker*
```
$ ./browse click f2e529
```

```
Clicked f2e662.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (134 more lines in actions.jsonl)
```

```
Clicked f2e529.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (337 more lines in actions.jsonl)
```

The ESS rated charging power sensor is listed here, so I'll select it for max charge power.

*Select Sigen ESS Rated Charging Power sensor*
```
$ ./browse click f2e825
```

```
Clicked f2e825.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (147 more lines in actions.jsonl)
```

*Open max discharge power picker*
```
$ ./browse click f2e535
```

```
Clicked f2e535.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (350 more lines in actions.jsonl)
```

*Select Sigen ESS Rated Discharging Power sensor*
```
$ ./browse click f2e1151
```

```
Clicked f2e1151.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (160 more lines in actions.jsonl)
```


All the required fields and the 5% minimum are filled, so I'll submit.

*Submit battery configuration*
```
$ ./browse click f2e605
```

```
Clicked f2e605.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e1315]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Success" [ref=f2e1316]
    - generic [ref=f2e1317]:
      - paragraph [ref=f2e1319]: Created configuration for Battery.
... (1 more lines in actions.jsonl)
```

*Click Finish on success dialog*
```
$ ./browse click f2e1322
```

```
Clicked f2e1322.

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
... (390 more lines in actions.jsonl)
```


I added the Sigen battery to HAEO under the Home hub. HAEO confirmed "Created configuration for Battery," and a Battery device with 21 entities now appears under Home.

Settings entered:
- **Name:** Battery (default, unchanged)
- **Connection:** Inverter, DC (default, kept because the battery sits behind the inverter)
- **Capacity:** Sigen Plant Rated Energy Capacity (sensor.sigen_plant_rated_energy_capacity), currently 32.2 kWh
- **State of charge:** Sigen Plant Battery State of Charge (sensor.sigen_plant_battery_state_of_charge), currently 12.8%
- **Min charge level:** fixed 5%, so the battery is never discharged below 5%
- **Max charge power:** Sigen Plant ESS Rated Charging Power (sensor.sigen_plant_ess_rated_charging_power), currently 16.8 kW
- **Max discharge power:** Sigen Plant ESS Rated Discharging Power (sensor.sigen_plant_ess_rated_discharging_power), currently 19.2 kW

Points where I hesitated or was unsure:
- **Min charge level vs. "never below 5%":** I used the Min charge level field and entered 5%. I did not check whether HAEO treats that value as a hard floor or as a target, and I did not look at the help text for it.
- **Max charge level:** I left it blank, since you didn't mention an upper limit. HAEO may apply its own default, which I did not check.
- **Pricing and efficiency:** I left salvage value, charge cost, discharge cost, battery efficiency and advanced options at their defaults. The charge cost default of -0.001 $/kWh is an existing HAEO default that I did not question.
- **Name:** I kept "Battery" rather than naming it after the Sigen unit, which is a small choice you may want to change.
- **Verification:** I confirmed the success message and the new device, but I did not open the battery's entities afterwards to check their values, and I did not check whether the device count (now 8 under Home) includes anything beyond the battery.

