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

*Click Add hub button*
```
$ ./browse click f2e102
```

```
Clicked f2e102.

Page: /config/integrations/integration/haeo
- alertdialog "HAEO setup" [ref=f2e416]:
  - generic [ref=f2e417]:
    - banner [ref=f2e419]:
      - generic [ref=f2e420]:
        - generic "Close" [ref=f2e423]:
          - button "Close" [ref=f2e424] [cursor=pointer]
        - generic "HAEO setup" [ref=f2e429]
        - link [ref=f2e431] [cursor=pointer]:
          - /url: https://github.com/hass-energy/haeo
... (37 more lines in actions.jsonl)
```


I opened the "Add hub" dialog by mistake. That would create a new home, and the task is to add a grid to the existing "Home" hub. I'll close it and use the "Grid" element button instead.

*Close the Add hub dialog without saving*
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

*Click Grid element button to add grid*
```
$ ./browse click f2e105
```

```
Clicked f2e105.

Page: /config/integrations/integration/haeo
- alertdialog "Grid configuration" [ref=f2e494]:
  - generic [ref=f2e495]:
    - banner [ref=f2e497]:
      - generic [ref=f2e498]:
        - generic "Close" [ref=f2e501]:
          - button "Close" [ref=f2e502] [cursor=pointer]
        - generic "Grid configuration" [ref=f2e507]
    - generic [ref=f2e510]:
      - generic [ref=f2e511]:
... (43 more lines in actions.jsonl)
```


The Grid form is open. The connection is already set to Switchboard, which is right for a grid meter. Next I'll look at the import price picker to find the Amber Express entities.

*Open import price entity picker*
```
$ ./browse click f2e563
```

```
Clicked f2e563.

Page: /config/integrations/integration/haeo
- alertdialog "Grid configuration" [ref=f2e494]:
  - generic [ref=f2e495]:
    - banner [ref=f2e497]:
      - generic [ref=f2e498]:
        - generic "Close" [ref=f2e501]:
          - button "Close" [ref=f2e502] [cursor=pointer]
        - generic "Grid configuration" [ref=f2e507]
    - generic [ref=f2e510]:
      - generic [ref=f2e511]:
... (56 more lines in actions.jsonl)
```


The picker lists Amber's General Price and Feed In Price sensors. Buying uses the general price, so I'm selecting that one for import.

*Select Amber Express general price for import*
```
$ ./browse click f2e596
```

```
Clicked f2e596.

Page: /config/integrations/integration/haeo
- alertdialog "Grid configuration" [ref=f2e494]:
  - generic [ref=f2e495]:
    - banner [ref=f2e497]:
      - generic [ref=f2e498]:
        - generic "Close" [ref=f2e501]:
          - button "Close" [ref=f2e502] [cursor=pointer]
        - generic "Grid configuration" [ref=f2e507]
    - generic [ref=f2e510]:
      - generic [ref=f2e511]:
... (54 more lines in actions.jsonl)
```

Import price is set to the General Price. Now I'll open the export price picker.

*Open export price entity picker*
```
$ ./browse click f2e569
```

```
Clicked f2e569.

Page: /config/integrations/integration/haeo
- alertdialog "Grid configuration" [ref=f2e494]:
  - generic [ref=f2e495]:
    - banner [ref=f2e497]:
      - generic [ref=f2e498]:
        - generic "Close" [ref=f2e501]:
          - button "Close" [ref=f2e502] [cursor=pointer]
        - generic "Grid configuration" [ref=f2e507]
    - generic [ref=f2e510]:
      - generic [ref=f2e511]:
... (67 more lines in actions.jsonl)
```

*Select Amber Express feed-in price for export*
```
$ ./browse click f2e630
```

```
Clicked f2e630.

Page: /config/integrations/integration/haeo
- alertdialog "Grid configuration" [ref=f2e494]:
  - generic [ref=f2e495]:
    - banner [ref=f2e497]:
      - generic [ref=f2e498]:
        - generic "Close" [ref=f2e501]:
          - button "Close" [ref=f2e502] [cursor=pointer]
        - generic "Grid configuration" [ref=f2e507]
    - generic [ref=f2e510]:
      - generic [ref=f2e511]:
... (65 more lines in actions.jsonl)
```

Both prices are set. Next I'll open Power limits to enter the 55 kW import and 30 kW export caps.

*Expand Power limits section*
```
$ ./browse click f2e573
```

```
Clicked f2e573.

Page: /config/integrations/integration/haeo
- alertdialog "Grid configuration" [ref=f2e494]:
  - generic [ref=f2e495]:
    - banner [ref=f2e497]:
      - generic [ref=f2e498]:
        - generic "Close" [ref=f2e501]:
          - button "Close" [ref=f2e502] [cursor=pointer]
        - generic "Grid configuration" [ref=f2e507]
    - generic [ref=f2e510]:
      - generic [ref=f2e511]:
... (90 more lines in actions.jsonl)
```


The power limits default to a fixed 100 kW for both import and export. I'll open the import limit's fixed value to change it to 55 kW.

*Open import limit fixed value to edit*
```
$ ./browse click f2e675
```

```
Clicked f2e675.

Page: /config/integrations/integration/haeo
- alertdialog "Grid configuration" [ref=f2e494]:
  - generic [ref=f2e495]:
    - banner [ref=f2e497]:
      - generic [ref=f2e498]:
        - generic "Close" [ref=f2e501]:
          - button "Close" [ref=f2e502] [cursor=pointer]
        - generic "Grid configuration" [ref=f2e507]
    - generic [ref=f2e510]:
      - generic [ref=f2e511]:
... (89 more lines in actions.jsonl)
```


The import limit field is now an editable box showing "100". I'll replace that with 55.

*Enter 55 as the import limit*
```
$ ./browse type f2e683 55
```

```
Typed into f2e683.

Page: /config/integrations/integration/haeo
- alertdialog "Grid configuration" [ref=f2e494]:
  - generic [ref=f2e495]:
    - banner [ref=f2e497]:
      - generic [ref=f2e498]:
        - generic "Close" [ref=f2e501]:
          - button "Close" [ref=f2e502] [cursor=pointer]
        - generic "Grid configuration" [ref=f2e507]
    - generic [ref=f2e510]:
      - generic [ref=f2e511]:
... (89 more lines in actions.jsonl)
```

A "Fixed value 55 kW" option is offered. I'll select it.

*Select fixed value 55 kW for import limit*
```
$ ./browse click f2e707
```

```
Clicked f2e707.

Page: /config/integrations/integration/haeo
- alertdialog "Grid configuration" [ref=f2e494]:
  - generic [ref=f2e495]:
    - banner [ref=f2e497]:
      - generic [ref=f2e498]:
        - generic "Close" [ref=f2e501]:
          - button "Close" [ref=f2e502] [cursor=pointer]
        - generic "Grid configuration" [ref=f2e507]
    - generic [ref=f2e510]:
      - generic [ref=f2e511]:
... (90 more lines in actions.jsonl)
```

Import limit is now 55 kW. Next I'll remove the default 100 kW export limit so I can set it to 30 kW.

*Remove default 100 kW export limit*
```
$ ./browse click f2e695
```

```
Clicked f2e695.

Page: /config/integrations/integration/haeo
- alertdialog "Grid configuration" [ref=f2e494]:
  - generic [ref=f2e495]:
    - banner [ref=f2e497]:
      - generic [ref=f2e498]:
        - generic "Close" [ref=f2e501]:
          - button "Close" [ref=f2e502] [cursor=pointer]
        - generic "Grid configuration" [ref=f2e507]
    - generic [ref=f2e510]:
      - generic [ref=f2e511]:
... (285 more lines in actions.jsonl)
```


The 100 kW export limit is gone and the export box is empty. I'll type 30 there.

*Enter 30 in export limit field*
```
$ ./browse type f2e698 30
```

```
Typed into f2e698.

Page: /config/integrations/integration/haeo
- alertdialog "Grid configuration" [ref=f2e494]:
  - generic [ref=f2e495]:
    - banner [ref=f2e497]:
      - generic [ref=f2e498]:
        - generic "Close" [ref=f2e501]:
          - button "Close" [ref=f2e502] [cursor=pointer]
        - generic "Grid configuration" [ref=f2e507]
    - generic [ref=f2e510]:
      - generic [ref=f2e511]:
... (89 more lines in actions.jsonl)
```

*Select fixed value 30 kW for export limit*
```
$ ./browse click f2e1025
```

```
Clicked f2e1025.

Page: /config/integrations/integration/haeo
- alertdialog "Grid configuration" [ref=f2e494]:
  - generic [ref=f2e495]:
    - banner [ref=f2e497]:
      - generic [ref=f2e498]:
        - generic "Close" [ref=f2e501]:
          - button "Close" [ref=f2e502] [cursor=pointer]
        - generic "Grid configuration" [ref=f2e507]
    - generic [ref=f2e510]:
      - generic [ref=f2e511]:
... (90 more lines in actions.jsonl)
```

Power limits now read 55 kW import and 30 kW export, and both prices are set. I'll submit the grid form.

*Submit grid configuration*
```
$ ./browse click f2e578
```

```
Clicked f2e578.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e1040]:
  - generic [ref=f2e495]:
    - banner [ref=f2e497]:
      - generic [ref=f2e498]:
        - generic "Close" [ref=f2e501]:
          - button "Close" [ref=f2e502] [cursor=pointer]
        - generic "Success" [ref=f2e1041]
    - generic [ref=f2e1042]:
      - paragraph [ref=f2e1044]: Created configuration for Grid.
... (1 more lines in actions.jsonl)
```

*Click Finish on success dialog*
```
$ ./browse click f2e1047
```

```
Clicked f2e1047.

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


The grid connection is added to the Home hub, and HAEO reports "Created configuration for Grid."

- **Import price:** Amber Express - Home General Price (`sensor.amber_express_home_general_price`).
- **Export price:** Amber Express - Home Feed In Price (`sensor.amber_express_home_feed_in_price`).
- **Import limit:** 55 kW.
- **Export limit:** 30 kW.
- **Connection:** Switchboard (AC). This was pre-selected and fits a grid meter.
- **Name:** "Grid" (default).

The Home hub now shows a Grid device with 12 entities.

I did not check the new entity states after saving.

Points where I hesitated or made a mistake:
- **Wrong dialog opened first:** I clicked the top "Add hub" button by mistake. That would have created a second home. I closed it without submitting, and the Hubs list still shows only "Home".
- **Export limit field:** The default 100 kW export limit was a selected chip, and I had to remove it before typing 30. I then picked the "Fixed value 30 kW" option. Both limits show as fixed values in the final form, but I did not reopen the saved entry to confirm them.
- **Import price choice:** The picker's "Add all" option would have added both price sensors to one field. I picked only the General Price for import and only the Feed In Price for export, as you described.

