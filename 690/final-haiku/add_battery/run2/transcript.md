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


*Click the Battery button to add a battery element*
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


The battery is connected through the inverter, so the default "Inverter, DC" connection is correct. Next I'll find the capacity sensor.

*Open the Capacity entity picker*
```
$ ./browse click f2e485
```

*Search Capacity picker for Sigenergy entities*
```
$ ./browse type f2e485 Sigenergy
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
... (105 more lines in actions.jsonl)
```


*Select Sigen Plant Rated Energy Capacity sensor*
```
$ ./browse click f2e610
```

```
Error: Locator.click: Timeout 3000ms exceeded.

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


The option went stale after I typed. I'll refine the search to the exact sensor name.

*Refine capacity search to the rated energy sensor*
```
$ ./browse type f2e485 sigen_plant_rated_energy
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

*Select the Sigen Plant Rated Energy Capacity option*
```
$ ./browse click f2e619
```

```
Clicked f2e619.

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


Capacity is set. Next, the state of charge sensor. I'll search the picker for Sigen entities.

*Open the State of charge picker*
```
$ ./browse click f2e491
```

*Search state of charge picker for Sigen sensors*
```
$ ./browse type f2e491 sigen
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

```
Typed into f2e491.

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
$ ./browse click f2e645
```

```
Clicked f2e645.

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


SOC is set. Now the minimum charge level, which should be 5%.

*Focus the Min charge level field*
```
$ ./browse click f2e507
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


The field accepts a typed number as a fixed value. I'll enter 5 and confirm it.

*Type 5 into Min charge level*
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

*Select Fixed value 5 % for min charge level*
```
$ ./browse click f2e671
```

```
Clicked f2e671.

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


Min charge is 5%. Next, the charge power limit. I'll search for the ESS rated charging power sensor.

*Focus the Max charge power field*
```
$ ./browse click f2e529
```

*Search Max charge power picker for ESS rated sensors*
```
$ ./browse type f2e529 ESS rated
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

```
Typed into f2e529.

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
... (151 more lines in actions.jsonl)
```

*Select Sigen Plant ESS Rated Charging Power sensor*
```
$ ./browse click f2e834
```

```
Clicked f2e834.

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

Charge power is set. Now the discharge power limit.

*Focus the Max discharge power field*
```
$ ./browse click f2e535
```

*Search discharge power picker for ESS rated discharging sensor*
```
$ ./browse type f2e535 ESS rated discharging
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

```
Typed into f2e535.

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
... (156 more lines in actions.jsonl)
```

*Select Sigen Plant ESS Rated Discharging Power sensor*
```
$ ./browse click f2e1167
```

```
Clicked f2e1167.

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


All required fields are filled: capacity, state of charge, 5% minimum, and both power limits. Submitting now.

*Submit the battery configuration*
```
$ ./browse click f2e605
```

```
Clicked f2e605.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e1325]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Success" [ref=f2e1326]
    - generic [ref=f2e1327]:
      - paragraph [ref=f2e1329]: Created configuration for Battery.
... (1 more lines in actions.jsonl)
```

*Click Finish on the success dialog*
```
$ ./browse click f2e1332
```

```
Clicked f2e1332.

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


*Report that the battery was added to HAEO*
```
$ ./browse done "Added the Sigenergy battery to the Home HAEO hub as 'Battery' (Inverter/DC connection). Capacity: sensor.sigen_plant_rated_energy_capacity (32.2 kWh). State of charge: sensor.sigen_plant_battery_state_of_charge (12.8%). Min charge level: fixed 5%. Max charge power: sensor.sigen_plant_ess_rated_charging_power (16.8 kW). Max discharge power: sensor.sigen_plant_ess_rated_discharging_power (19.2 kW). The Battery device now appears under Home with 21 entities."
```

```
Recorded. You can stop now.
```

The Sigenergy battery is now added to HAEO under your Home hub as "Battery", and it shows up as a device with 21 entities.

- **Connection:** Inverter (DC), since the battery sits behind the inverter.
- **Capacity:** Sigen Plant Rated Energy Capacity (32.2 kWh).
- **State of charge:** Sigen Plant Battery State of Charge (12.8%).
- **Min charge level:** fixed 5%.
- **Max charge power:** Sigen Plant ESS Rated Charging Power (16.8 kW).
- **Max discharge power:** Sigen Plant ESS Rated Discharging Power (19.2 kW).

I did not check the entity values after saving. I left max charge level, pricing, battery efficiency and advanced settings at their defaults, since you didn't mention them.

Where I hesitated or was unsure:
- **Connection type:** I kept the default "Inverter, DC" because you said the battery is connected through the inverter. I did not check the alternative "Switchboard, AC" option against your wiring.
- **Min charge level:** I entered 5 as a fixed value, which the picker showed as "5 %". I assumed the field takes a percentage, as the unit suggested, and did not confirm how HAEO interprets it.
- **Picker timing:** When I typed in the pickers, the option list went stale and one click timed out. I retyped a more specific search and selected the sensor again. Each final selection showed the correct sensor in the field.
- **Battery name:** I kept the default name "Battery" rather than something more specific like "Sigenergy Battery". This is cosmetic, but it may be harder to tell apart from other batteries later.
- **Max charge level:** You didn't mention an upper limit, so I left it blank. I did not decide whether it should default to 100%.

