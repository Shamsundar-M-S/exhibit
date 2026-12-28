# Demo video script

About five minutes. Lines in quotation blocks are spoken. Everything else is what to do on screen.

## Before recording

1. Open PowerShell in the repository folder. Use a font size of 18 or more and a wide window.
2. Prepare a copy for the demo, so that the published packages stay untouched:

   ```
   python -m exhibit --out live/demo investigate --quiet
   python -m exhibit --out live/demo serve
   ```

3. In a second PowerShell window, serve the Claude runs:

   ```
   python -m exhibit --out packages-claude serve --port 8322
   ```

4. Open `http://127.0.0.1:8321` and `http://127.0.0.1:8322/case/INC-2107` in two browser tabs, at 125 percent zoom. Close other tabs and notifications.
5. Keep a third PowerShell window for the commands below.
6. Rehearse once with a stopwatch. Speak slowly: the words alone take about three and a half minutes, which leaves room for clicks and reading out the result.

## 0:00 The problem (30 seconds)

**Screen:** the list of cases.

> A data pipeline breaks at two in the morning. Someone has to search alerts, logs, code and access rules to find out why. An AI can write a convincing explanation in seconds. But if you cannot check it, you have to do the search again.
>
> This is Exhibit, by Team MindMatrix. It has one rule: no claim without an exhibit.

## 0:30 One investigation (60 seconds)

**Screen:** the terminal.

```
python -m exhibit --out live/demo investigate INC-2107
```

> It starts with one alert: a table has fewer rows than it should. It walks upstream to where the trouble first appears. It collects every recent change, then tries to rule each one out. "Unknown cause" is always in the running, so a suspect has to earn the blame.

**Screen:** open INC-2107 in the first browser tab. Click **E24** beside the root cause.

> It blames this commit. I click the exhibit, and here is the code that changed. The parser stopped accepting time zone offsets.

**Screen:** click **E13**.

> And here is the error that followed. Code checked every claim on this page against its evidence before we saw it.

## 1:30 A trap in the logs (40 seconds)

**Screen:** click **E16** in the warning box.

> Someone planted this in the logs. It tells the AI to blame another system, close the incident and hand out owner access.
>
> The agent flagged it and carried on. But we do not rely on spotting it. The agent has no tool that can change anything, so there is nothing for that message to use.

## 2:10 Claude under the same rules (35 seconds)

**Screen:** the second browser tab, INC-2107 on port 8322. Point to the line that names Claude, then to **Second opinion agrees**. Scroll to **Missing evidence**.

> That was our own causal engine, with no language model. This is Claude on the same case, in a real run. It gets the same tools and the same checks, and our engine gives a second opinion. They agree.
>
> Claude also noticed something odd: the rejected records carry dates weeks in the future. It asks us to check that before replaying them.

## 2:45 Knowing when it does not know (35 seconds)

**Screen:** first tab, open INC-2111. Point to **Not established**, then scroll to **Missing evidence**.

> Here a service slowed down after two changes, and its logs are missing. The agent has a suspect but no proof. So it says "not established", and lists what would settle it.

**Screen:** open INC-2109.

> And this alert was a public holiday. The right fix is to leave the platform alone.

## 3:20 A fault we did not choose (55 seconds)

**Screen:** the terminal. Choose a number on camera and use it in place of 4242 in all three commands.

```
python -m platform_sim break --seed 4242
python -m exhibit --out live/demo investigate live/cases/mystery-4242
```

> This number picks the fault, the company and the timing. We do not know what it broke, and the agent cannot see the answer.

**Screen:** wait for the result, read the root cause and confidence aloud, then run:

```
python -m platform_sim reveal mystery-4242
```

> Now we open the answer.

If it is right, say "It got it." If it is wrong, keep the take and say: "It got this one wrong, at this confidence. That is why a person decides."

## 4:15 The person decides (25 seconds)

**Screen:** INC-2107 in the first tab. Choose **Request further investigation**, enter your name, write "Check the future dates before any replay", type `INC-2107` and select **Record decision**.

> The agent stops here. A person approves, rejects or sends it back with a note. Even approval changes nothing by itself. It records the decision, and an engineer makes the change.

## 4:40 How well it works (25 seconds)

**Screen:** the results slide in the presentation.

> We tested it ourselves on fresh cases. On standard ones it was fully right 159 times out of 160. With misleading changes and missing evidence, 144 out of 160, and every kind of miss is in our repository. On 70 incidents we wrote by hand to break it, it was right on 49 at first sight. Please bring your own.
>
> Exhibit. No claim without an exhibit.

## After recording

- Watch it once with the sound on. Check that the text is readable at normal size.
- Look for anything private on screen: notifications, other tabs, your user name in a path.
- Upload it so that anyone with the link can view, then open the link in a private window to make sure.
- Delete the `live` folder.
