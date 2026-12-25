# Indian Startup Funding Analysis (2015-2020)

I analysed 3,044 Indian startup funding deals to find out where the money
actually went, and how big a normal funding round really is.

The short answer: the average deal size is $18.4 million, but the median is
$1.75 million. That's a 10.5x gap. So when you read that "the average Indian
startup raises $18 million", that number is describing almost nobody.

## Why the average is so wrong

The top 5 deals in this dataset account for 27% of all the money in it. Just
five. They are Rapido ($3.9B), Flipkart ($2.5B and $1.4B in two separate
rounds) and Paytm ($1.4B and $1.0B). Rounds that size pull the average up past
the point where it means anything.

So I used the median everywhere instead.

![Mean vs median deal size by sector](charts/04_mean_vs_median.png)

Every single sector shows the same gap. E-Commerce has an average of $42.5M
and a median of $3M, which is a 14x difference. Logistics is the closest to
normal, at $10.2M against $6M.

## Lots of deals doesn't mean lots of money

This was the thing I found most interesting.

| Sector | Deals | Median deal |
| --- | --- | --- |
| Consumer Internet | 590 | $1.00M |
| Technology | 320 | $1.55M |
| E-Commerce | 206 | $3.00M |
| FinTech | 73 | $6.24M |
| Healthcare | 52 | $3.05M |
| EdTech | 38 | $1.25M |
| Food & Beverage | 28 | $2.00M |
| Logistics | 27 | $6.00M |

Consumer Internet has 8 times more deals than FinTech. But a typical FinTech
round is 6 times bigger.

If you only looked at a chart of deal counts, you'd think Consumer Internet was
where all the money was going. It isn't. It's where all the small cheques are
going.

![Funding deals by sector](charts/02_deals_by_sector.png)

## 2016 was strange

| Year | Deals | Total raised |
| --- | --- | --- |
| 2015 | 934 | $8.7B |
| 2016 | 993 | $3.8B |
| 2017 | 687 | $10.4B |
| 2018 | 309 | $5.1B |

2016 had the most deals of any year and almost the least money. Then 2017 had
31% fewer deals than 2016 but 2.7 times the money.

So deal count and money move independently. I read up on this afterwards and it
matches what people call the 2016 funding slowdown. Small rounds kept happening,
but the big late-stage cheques stopped, then came back in 2017.

I put deal count and total money in two separate panels rather than on one plot.
They're in different units, so putting them together with two y-axes would mean
comparing two scales that have nothing to do with each other.

![Deal count and capital per year](charts/03_funding_by_year.png)

## Where the companies are

![Funding deals by city](charts/01_deals_by_city.png)

Delhi NCR (893) and Bengaluru (848) between them have 61% of all the deals that
list a city. Add Mumbai (572) and three cities cover 81% of everything.

After that it drops off a cliff. Pune has 112 and Hyderabad has 100.

## Investors

![Most active investors](charts/05_top_investors.png)

Sequoia Capital did 72 deals and Accel Partners did 68.

Two of the top ten aren't firms at all. Ratan Tata (31 deals) and Rajan Anandan
(28) are individual people. I didn't expect individual angels to show up that
high on the list.

## The data

From Kaggle: [Indian Startup Funding](https://www.kaggle.com/datasets/sudalairajkumar/indian-startup-funding).
3,044 rows, January 2015 to early 2020. One row per reported funding deal.

## Cleaning it up

Most of my time went here, not on the analysis.

**Dates.** Some of them were typed wrong, like `05/072018` with a missing slash,
and `22/01//2015` with a double one. 3 were broken past fixing so I dropped them.
A couple parsed "successfully" into year 15, which obviously isn't a year, so I
added a filter for anything outside 2010-2025.

**Amounts.** Stored as text with commas in them, plus words like "undisclosed"
and "N/A". I stripped those down to numbers. 971 deals (32%) have no usable
amount at all.

**Cities.** Bangalore and Bengaluru were being counted as two different cities.
Same with Delhi, New Delhi, Noida and Gurgaon, which are all basically Delhi NCR.
I mapped them together and got from 86 city names down to 79. Some rows list two
places like "Bangalore / Palo Alto", so I kept the first one.

I also had a bug here for a while where blank cities were turning into a city
called "Nan" with 180 deals in it. Took me a bit to spot.

**Sectors.** `ECommerce`, `eCommerce` and `E-Commerce` were all separate. So were
`Food & Beverage` and `Food And Beverage`, and `IT` and `Technology`. I merged the
obvious ones, 821 names down to 784.

**Investors.** `Undisclosed Investors` and `Undisclosed investors` were showing up
as two separate entries in my top investors chart, which is wrong twice over,
because neither of them is an investor. I merged them and then removed them.

**A parsing bug I caused myself.** Some cells store mangled characters as
literal text, like `\xc2\xa020,000,000`. My first cleaning pass stripped
everything that wasn't a digit. That removed the backslashes and letters but
kept the `2` and the `0`, which ended up glued to the front of the number,
turning $20,000,000 into $2,020,000,000. Four 2015 deals were inflated 100x
this way, putting about $8 billion of imaginary funding into that year. Before
I caught it, 2015 looked like it raised $16.9B instead of $8.7B, and the mean
deal size came out at $22.3M instead of $18.4M.

I found it by printing the five largest deals. Three of them were 2,020 /
2,019 / 2,016 million, and those are years, not amounts. The fix is to strip
the escape sequences before pulling the digits out.

One other thing: I don't read the column names directly, I search for them by
keyword. This file goes around in a few different versions and the headers don't
match between them. `City  Location` has two spaces in it and `InvestmentnType`
is spelled wrong in the original.

## What this analysis can't tell you

**2019 and 2020 are not in the year chart.** 2019 only has 111 deals and 2020 has
7. That is not a real crash, Indian funding was fine in 2019. The dataset just
stops being properly updated. 2019 is misleading in both directions actually,
too few deals recorded, but a high total because the few it did record were big
ones.

**A third of the deals have no amount.** So all the deal size numbers here only
cover 2,073 deals, not 3,044. Undisclosed rounds are probably smaller ones, which
means my medians are likely a bit too high.

**The amounts are self reported** and nobody checked them.

**The largest deal is probably wrong.** Rapido Bike Taxi shows $3.9B in August
2019. Rapido was a small bike-taxi company then and raised nothing close to
that. The figure is written in Indian digit grouping as 3,90,00,00,000, and
Rs 390 crore is about $55M, which is a believable round for them. So this looks
like a rupee amount sitting in a column labelled USD. I left it in rather than
guess at a correction, but it does inflate the mean and the top 5 share.

**Sector names are free text**, so even after cleaning there are still 784 of
them, most appearing once or twice. I only charted sectors with 20 or more deals.

**I merged Health And Wellness into Healthcare.** This is arguable. A gym isn't a
hospital. But there were only 6 of them so there wasn't much point keeping them
apart.

And this is all descriptive. I'm not claiming anything causes anything.

## Running it

```bash
pip install pandas numpy matplotlib
python startup_funding_analysis.py
```

Download the CSV from the Kaggle link above and change `DATA_FILE` to wherever
your CSV is. Charts are saved into a `charts/` folder.

Built with Python, pandas, numpy and matplotlib.
