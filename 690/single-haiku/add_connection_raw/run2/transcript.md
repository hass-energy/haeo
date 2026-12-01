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
... (362 more lines in actions.jsonl)
```

I'll open the Home hub's Configure page, then add a Connection element.

*Click Configure on the Home hub*
```
$ ./browse click f2e159
```

```
Clicked f2e159.

Page: /config/integrations/integration/haeo
- alertdialog "HAEO settings" [ref=f2e478]:
  - generic [ref=f2e479]:
    - banner [ref=f2e481]:
      - generic [ref=f2e482]:
        - generic "Close" [ref=f2e485]:
          - button "Close" [ref=f2e486] [cursor=pointer]
        - generic "HAEO settings" [ref=f2e491]
        - link [ref=f2e493] [cursor=pointer]:
          - /url: https://github.com/hass-energy/haeo
... (31 more lines in actions.jsonl)
```


That opened the Home hub's settings, not element creation. I'll close it and use the "Connection" button on the main page instead.

*Close HAEO settings dialog*
```
$ ./browse click f2e486
```

*Check page state after closing dialog*
```
$ ./browse look
```

```
Clicked f2e486.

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
... (364 more lines in actions.jsonl)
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

*Click Connection element button*
```
$ ./browse click f2e126
```

```
Clicked f2e126.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e551]:
  - generic [ref=f2e552]:
    - banner [ref=f2e554]:
      - generic [ref=f2e555]:
        - generic "Close" [ref=f2e558]:
          - button "Close" [ref=f2e559] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e564]
    - generic [ref=f2e567]:
      - generic [ref=f2e568]:
... (22 more lines in actions.jsonl)
```


The connection form already has Source = Inverter and Target = Switchboard. The 10 kW limit probably belongs in a segment, so I'll check the "Add a segment here" option.

*Click Add a segment here*
```
$ ./browse click f2e589
```

```
Clicked f2e589.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e551]:
  - generic [ref=f2e552]:
    - banner [ref=f2e554]:
      - generic [ref=f2e555]:
        - generic "Close" [ref=f2e558]:
          - button "Close" [ref=f2e559] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e564]
    - generic [ref=f2e567]:
      - generic [ref=f2e568]:
... (26 more lines in actions.jsonl)
```

The segment types are Limit, Price, and Efficiency. A cable rating is a power limit, so I'll choose Limit.

*Choose Limit segment type*
```
$ ./browse click f2e601
```

```
Clicked f2e601.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e551]:
  - generic [ref=f2e552]:
    - banner [ref=f2e554]:
      - generic [ref=f2e555]:
        - generic "Close" [ref=f2e558]:
          - button "Close" [ref=f2e559] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e564]
    - generic [ref=f2e567]:
      - generic [ref=f2e568]:
... (34 more lines in actions.jsonl)
```


The Limit field accepts either an entity or a typed value. I'll enter 10.

*Enter 10 in the Limit field*
```
$ ./browse type f2e636 10
```

```
Typed into f2e636.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e551]:
  - generic [ref=f2e552]:
    - banner [ref=f2e554]:
      - generic [ref=f2e555]:
        - generic "Close" [ref=f2e558]:
          - button "Close" [ref=f2e559] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e564]
    - generic [ref=f2e567]:
      - generic [ref=f2e568]:
... (41 more lines in actions.jsonl)
```

The dropdown offers "Fixed value 10 kW", which is the unit I need. I'll select it.

*Select Fixed value 10 kW option*
```
$ ./browse click f2e645
```

```
Clicked f2e645.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e551]:
  - generic [ref=f2e552]:
    - banner [ref=f2e554]:
      - generic [ref=f2e555]:
        - generic "Close" [ref=f2e558]:
          - button "Close" [ref=f2e559] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e564]
    - generic [ref=f2e567]:
      - generic [ref=f2e568]:
... (42 more lines in actions.jsonl)
```


The limit is set to 10 kW. I'll give the connection a descriptive name, since "Connection" is the default, and then submit.

*Rename connection to Inverter to Switchboard*
```
$ ./browse type f2e578 "Inverter to Switchboard"
```

```
Typed into f2e578.

Page: /config/integrations/integration/haeo
- alertdialog "Connection configuration" [ref=f2e551]:
  - generic [ref=f2e552]:
    - banner [ref=f2e554]:
      - generic [ref=f2e555]:
        - generic "Close" [ref=f2e558]:
          - button "Close" [ref=f2e559] [cursor=pointer]
        - generic "Connection configuration" [ref=f2e564]
    - generic [ref=f2e567]:
      - generic [ref=f2e568]:
... (42 more lines in actions.jsonl)
```

*Submit the connection*
```
$ ./browse click f2e598
```

```
Clicked f2e598.

Page: /config/integrations/integration/haeo
- alertdialog "Success" [ref=f2e660]:
  - generic [ref=f2e552]:
    - banner [ref=f2e554]:
      - generic [ref=f2e555]:
        - generic "Close" [ref=f2e558]:
          - button "Close" [ref=f2e559] [cursor=pointer]
        - generic "Success" [ref=f2e661]
    - generic [ref=f2e662]:
      - paragraph [ref=f2e664]: Created configuration for Inverter to Switchboard.
... (1 more lines in actions.jsonl)
```

*Click Finish on success dialog*
```
$ ./browse click f2e667
```

```
Clicked f2e667.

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

*Report task completion*
```
$ ./browse done "Added a HAEO connection named 'Inverter to Switchboard' with source Inverter and target Switchboard. It has one Limit segment set to a fixed 10 kW. The success dialog confirmed creation, and the Home hub now lists the connection with 2 entities."
```

```
Recorded. You can stop now.
```

I added the connection from the Inverter to the Switchboard with a 10 kW limit. HAEO confirmed it was created, and the Home hub now lists "Inverter to Switchboard" as a Connection with 2 entities.

- **Connection setup:** Source is Inverter and target is Switchboard. Both were already selected when the form opened, so I left them alone.
- **Limit:** I added a Limit segment and picked the "Fixed value 10 kW" option. The unit shown was kW, which matches the cable rating.
- **Name:** I renamed the connection from the default "Connection" to "Inverter to Switchboard". You didn't ask for a name, so rename it if you prefer another.

I also hesitated in these places:
- **Wrong dialog first:** My first click was the Home hub's Configure button, which opened the optimizer's planning-horizon settings. I closed it without changing anything.
- **Limit type:** The segment options were Limit, Price, and Efficiency. I chose Limit because a cable rating is a power cap. I did not check how the other segment types behave.
- **Direction:** The form says a connection is one-way and that the reverse direction needs a second connection. Your cable limit applies from the inverter to the switchboard, so I created only that one.

