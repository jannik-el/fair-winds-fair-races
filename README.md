# seal-team
repo for project work

## todo
- [x] parse pdf data (joao & jannik)
    - [x] 2025 - 2015 (joao)
    - [x] 2015 - 2004 (jannik)
- [x] read wikipedia data (martin & cosmo)
- [ ] download ship images (adam)

- [x] create data schemas 
- [x] check 2013 data (martin)

    Our source (sailonboard.com) only has a prize list for 2013, with no times or race legs.
    STI never published result PDFs for 2013, unlike the years before and after.
    Best regards, Martin


- [x] what is rating
    - is the time correction factor (handicap)
    - [ ] we can calculate this for not existing by calculating real time / corrected = handicap (also known as rating) 
    - officially we will use the term "TCF" (time correction factor)
- [x] why did spaniel switch from b to c?
    - because their rig is modern but the vessel is older
- [ ] review ocr data (joao & adam)
- [ ] update vessel attributes (jannik)
    - add gross tonnage (where available)
    - annotate rig type
    - add loa (length over all) and sail area
    - add existing metrics into db
- [ ] Leg Work, the goal is to find the leg distances between ports. 


# Tasks
1. Repo
2. Data Sources
 - result pdf
 - Ship attributes(wiki)
 - ship images
 - Locations
 - yb - tracker(GPS)
 - weather data(wind speed, waves)

## Research Question
1. Handicap Bias?
  - Type(A, B. C)
  - Nationality
  - Host?
  - Rig Type
    
2. Predict Handicap
 - How change?
 - Reverse Engineer? Variable importance

3. Order of ships in a race?

## data-sources

- past race results and prizes: https://www.sailonboard.com/trophies-awards-prize-winners/ 
    - individual 2026 results: https://sailtraininginternational.org/yb-tracking-2026/ 
- list of tallships on wikipedia: https://en.wikipedia.org/wiki/Tall_ship
    - note on different vessel classes: https://sailtraininginternational.org/vessels/choose-right-vessel/ 
    - examples of indivual ships: https://en.wikipedia.org/wiki/Alexander_von_Humboldt_II , https://en.wikipedia.org/wiki/Fryderyk_Chopin_(ship)

