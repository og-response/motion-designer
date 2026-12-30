# The brief

One page that settles the film before anything is built. In plan mode present it for approval; when the user asked you to go ahead, write it and carry on. Save it as `brief.md` in the film folder, with `## Status` at the end.

**The name.** Spell the product as it spells itself: what the user called it; else the app's manifest (`CFBundleDisplayName`, `app_name` in `strings.xml`, `productName` in `tauri.conf.json` or `package.json`, `name` in `app.json` or `pubspec.yaml`); else the README's title. If they disagree, ask once. Never invent one.

**Read first**: README, onboarding and store text (what it does, in its own words); three to five real flows with their real names, found in the code; colours, fonts, logo, art, motion; which claims the code supports; screenshots, recordings, a build to capture.

**Three ideas, one choice.** Before writing, sketch three films that differ in world, device and form, one line each: for example the interface as a machine, a day in one person's life, a single object that changes. Throw out the first one that came to mind if any launch film could use it. Build the strongest; name the others in a line so the user can switch.

```
<NAME>: <A PROMISE IN TWO TO FOUR WORDS>
One paragraph: the idea in one sentence, for whom, where it will be watched, what they should feel and do.

<inputs>      what the film uses: screens and flows by name, art, music, footage; what is missing and how it will be made
<direction>   the world (one physical medium), palette, type, camera, how shots leave; the sound: role, tempo, instruments,
              where it falls silent; what to avoid
<structure>   the shot list: beat · picture · the one move · words · how it leaves. The biggest picture has its beat first
<build>       format, length, BPM and beats, template, which pictures are real and which are generated
<start>       what happens first, and anything only the user can decide
```

Every line has to fit only this product: its features by name, its data, its places. If a sentence would fit any app, rewrite it. Turn every adjective into something measurable ("bold" → a 300 px title on a 1080 px frame; "calm" → 92 BPM, moves of 1.2 s).
