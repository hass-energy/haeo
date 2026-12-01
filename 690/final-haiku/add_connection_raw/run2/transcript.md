# Transcript

*Show the current HAEO page*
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
... (362 more lines in actions.jsonl)
```


The hub's element list includes a "Connection" button, so I'll start there.

*Click the Connection button to add a connection*
```
$ ./browse click f2e126
```

```
Clicked f2e126.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e478]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e491]
    - generic [ref=f2e494]:
      - generic [ref=f2e495]:
... (22 more lines in actions.jsonl)
```


The source is already Inverter and the target is Switchboard. The limit probably goes in a segment, so I'll open the "Add a segment" option.

*Click Add a segment here*
```
$ ./browse click f2e516
```

```
Clicked f2e516.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e478]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e491]
    - generic [ref=f2e494]:
      - generic [ref=f2e495]:
... (26 more lines in actions.jsonl)
```

*Click Limit segment option*
```
$ ./browse click f2e528
```

```
Clicked f2e528.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e478]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e491]
    - generic [ref=f2e494]:
      - generic [ref=f2e495]:
... (34 more lines in actions.jsonl)
```


A Limit segment appeared with a field that accepts an entity or a typed value. I'll enter 10 there.

*Type 10 into the Limit value field*
```
$ ./browse type f2e563 10
```

```
Typed into f2e563.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e478]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e491]
    - generic [ref=f2e494]:
      - generic [ref=f2e495]:
... (41 more lines in actions.jsonl)
```


The dropdown offers "Fixed value 10 kW", which is the right choice.

*Select Fixed value 10 kW option*
```
$ ./browse click f2e572
```

```
Clicked f2e572.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e478]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e491]
    - generic [ref=f2e494]:
      - generic [ref=f2e495]:
... (42 more lines in actions.jsonl)
```


The 10 kW limit is set. I'll rename the connection from the generic "Connection" to something descriptive.

*Rename connection to Inverter to Switchboard*
```
$ ./browse type f2e505 "Inverter to Switchboard"
```

```
Typed into f2e505.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e478]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e491]
    - generic [ref=f2e494]:
      - generic [ref=f2e495]:
... (42 more lines in actions.jsonl)
```

*Submit the connection configuration*
```
$ ./browse click f2e525
```

```
Clicked f2e525.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e587]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "Success" [ref=f2e588]
    - generic [ref=f2e589]:
      - paragraph [ref=f2e591]: Created configuration for Inverter to Switchboard.
... (1 more lines in actions.jsonl)
```

*Click Finish on the success dialog*
```
$ ./browse click f2e594
```

```
Clicked f2e594.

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
... (402 more lines in actions.jsonl)
```

*Report that the connection was created*
```
$ ./browse done "Added a connection 'Inverter to Switchboard' in HAEO hub Home, source Inverter, target Switchboard, with one Limit segment set to a fixed value of 10 kW. The new connection device appears in the hub listing with 2 entities."
```

```
Recorded. You can stop now.
```

I added the connection from Inverter to Switchboard in the Home hub with a fixed 10 kW limit. HAEO confirmed "Created configuration for Inverter to Switchboard", and the new connection shows up in the hub's device list with 2 entities.

Points where I hesitated or was unsure:

- **Connection name:** The form defaulted to "Connection". I renamed it to "Inverter to Switchboard" so it's clear which path it covers. This wasn't in your instructions, so rename it if you prefer another name.
- **Limit segment:** The form offered a Limit segment with either an entity or a typed value. I picked the fixed-value option "10 kW" because you gave a fixed rating. The dropdown displayed kW, which matches your rating, but I didn't check the unit in any other place.
- **Direction:** The form says a connection is one-way. I left the source as Inverter and the target as Switchboard, which is the direction you asked for. The form also suggests a second connection with the endpoints swapped if you need power flowing back, and I did not add one because you didn't ask for it.
- **Verification:** I only checked the success message and the hub listing. I did not open the new connection afterwards to confirm the saved limit value.

