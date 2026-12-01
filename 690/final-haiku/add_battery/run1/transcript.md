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

*Click the Battery add button*
```
$ ./browse click f2e129
```

```
Clicked f2e129.

Page: /config/integrations/integration/haeo
- alertdialog "Buffer configuration" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "Buffer configuration" [ref=f2e429]
    - generic [ref=f2e432]:
      - generic [ref=f2e433]:
... (67 more lines in actions.jsonl)
```


I opened the Buffer dialog by mistake. I'll close it and click the Battery button.

*Close the Buffer configuration dialog*
```
$ ./browse click f2e424
```

```
Clicked f2e424.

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
... (314 more lines in actions.jsonl)
```

*Click the Battery add button*
```
$ ./browse click f2e117
```

```
Clicked f2e117.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (105 more lines in actions.jsonl)
```


The battery is behind the inverter, so the default "Inverter, DC" connection fits. Next I'll look up the capacity sensor.

*Open the Capacity entity picker*
```
$ ./browse click f2e653
```

```
Clicked f2e653.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (114 more lines in actions.jsonl)
```

*Select Sigen Plant Rated Energy Capacity sensor*
```
$ ./browse click f2e778
```

```
Clicked f2e778.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (118 more lines in actions.jsonl)
```

Capacity is set. Next is the State of charge sensor.

*Open the State of charge entity picker*
```
$ ./browse click f2e659
```

```
Clicked f2e659.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (127 more lines in actions.jsonl)
```

*Select Sigen Plant Battery State of Charge sensor*
```
$ ./browse click f2e804
```

```
Clicked f2e804.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (126 more lines in actions.jsonl)
```


Capacity and state of charge are both set. Next is the minimum charge level, which should be 5%.

*Focus the Min charge level field*
```
$ ./browse click f2e675
```

```
Clicked f2e675.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (135 more lines in actions.jsonl)
```

*Type 5 into Min charge level*
```
$ ./browse type f2e675 5
```

```
Typed into f2e675.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (133 more lines in actions.jsonl)
```

The picker offers "Fixed value 5 %", so I'll select that.

*Select fixed value 5 % for min charge level*
```
$ ./browse click f2e830
```

```
Clicked f2e830.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (134 more lines in actions.jsonl)
```


Min charge level is set to 5%. Next, the max charge power sensor.

*Open the Max charge power picker*
```
$ ./browse click f2e697
```

```
Clicked f2e697.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (337 more lines in actions.jsonl)
```

*Select Sigen Plant ESS Rated Charging Power sensor*
```
$ ./browse click f2e994
```

```
Clicked f2e994.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (147 more lines in actions.jsonl)
```

Max charge power is set to the ESS rated charging power sensor. Next, the max discharge power.

*Open the Max discharge power picker*
```
$ ./browse click f2e703
```

```
Clicked f2e703.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (350 more lines in actions.jsonl)
```

*Select Sigen Plant ESS Rated Discharging Power sensor*
```
$ ./browse click f2e1319
```

```
Clicked f2e1319.

Page: /config/integrations/integration/haeo
- alertdialog "Battery configuration" [ref=f2e584]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Battery configuration" [ref=f2e597]
    - generic [ref=f2e600]:
      - generic [ref=f2e601]:
... (160 more lines in actions.jsonl)
```


All required fields are filled: capacity, state of charge, min charge 5%, and both power limits. I'll submit.

*Submit the battery configuration*
```
$ ./browse click f2e773
```

```
Clicked f2e773.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e1483]:
  - generic [ref=f2e585]:
    - banner [ref=f2e587]:
      - generic [ref=f2e588]:
        - generic "Close" [ref=f2e591]:
          - button "Close" [ref=f2e592] [cursor=pointer]
        - generic "Success" [ref=f2e1484]
    - generic [ref=f2e1485]:
      - paragraph [ref=f2e1487]: Created configuration for Battery.
... (1 more lines in actions.jsonl)
```

*Click Finish on the success dialog*
```
$ ./browse click f2e1490
```

```
Clicked f2e1490.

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


*Report that the battery was added*
```
$ ./browse done "Added the Sigenergy battery to the Home HAEO hub as 'Battery' (Inverter DC connection). Capacity: Sigen Plant Rated Energy Capacity (32.2 kWh). State of charge: Sigen Plant Battery State of Charge. Min charge level: fixed 5%. Max charge power: Sigen Plant ESS Rated Charging Power (16.8 kW). Max discharge power: Sigen Plant ESS Rated Discharging Power (19.2 kW). The Battery device now appears under the Home hub with 21 entities."
```

```
Recorded. You can stop now.
```

I added the Sigenergy battery to the Home hub as "Battery", with the inverter DC connection. The Battery device now appears under Home with 21 entities.

- **Capacity:** Sigen Plant Rated Energy Capacity (32.2 kWh)
- **State of charge:** Sigen Plant Battery State of Charge (currently 12.8%)
- **Min charge level:** fixed 5%
- **Max charge power:** Sigen Plant ESS Rated Charging Power (16.8 kW)
- **Max discharge power:** Sigen Plant ESS Rated Discharging Power (19.2 kW)

I left max charge level, the pricing fields and the battery efficiency and advanced sections at their defaults. I did not check the new battery's entity values after setup.

Points where I hesitated or made a mistake:
- I opened the Buffer dialog by mistake when I meant to open Battery. I closed it without submitting, so no buffer was created.
- The Battery connection defaulted to "Inverter, DC". I kept it because you said the battery is connected through the inverter, but I did not verify that this is the right choice for a Sigenergy system.
- I left the Max charge level empty. Since you only gave a 5% floor, I did not set a ceiling.
- The Hubs list now shows a "Policies" device with 4 entities that was not there before. I did not add it myself and I do not know whether adding the battery created it.
- The 5% minimum is a fixed value entered as a number, which I chose from the picker's "Fixed value 5 %" option. I did not confirm that this is the field HAEO expects for a minimum state of charge.

