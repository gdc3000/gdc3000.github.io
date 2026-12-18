---
title: "How I use AI to manage my finances"
description: "An AI coding agent keeps our household books in plain text. What it does, what it costs, the trade-offs, and how to build your own."
pubDate: 2026-12-18
topics: [ai-data, investing]
---

I have a financial advisor that has read every transaction, statement, and paystub in our household, and I pay it no AUM or advisory fees. It’s an AI coding agent working from our household books. Since early 2026 it has caught a payroll mistake that had cost me over $2,400, cut about $100 a month in subscriptions, and helped us rebalance our investments and right-size our insurance. The whole system takes me about two hours a month and costs under $10 a month to run, plus an AI subscription I already pay for. I’ve never felt more in charge of our money.

I’m writing this because I believe anyone comfortable in a terminal could do the same: skip the expensive advisor, get their finances on track, and accept privacy and security trade-offs that I think are reasonable. It helps that I already knew a fair amount about investing, so I could tell when the advice was good. I cover the trade-offs below.

## The problem

I struggled for years to find the right finances app and get a handle on my finances in general. Despite significant effort and actually caring about this stuff more than many, I always felt like my system was falling short.

I tried Mint (which shut down), my own spreadsheets (tinkering overload), Tiller (less tinkering overload), Banktivity, and Monarch. Each had its strengths, and none could match our setup. Our finances are more complex than a typical household’s, with more accounts than these apps handle well. Every system required too much maintenance, especially since I like knowing where our money is going, down to what was in an Amazon order and how many subscriptions we pay for. Splitting categories and adding endless notes only gets you so far.

Most recently I spent 30 minutes or more a week categorizing expenses in Tiller. I saved tax receipts in a folder with no tie to the transactions they belonged to. I kept investments separate and sometimes updated numbers by hand to track net worth. I never reconciled against statements, so I couldn’t tell whether a feed had dropped transactions. Rebalancing across accounts didn’t happen, let alone tax-efficient rebalancing, because it took too much effort. I considered hiring a financial advisor just to manage the complexity even though I know a lot about investing.

For investments I tried Empower, but I worry about privacy with these apps, and it couldn’t help with the Bogleheads-style rebalancing I care about. I tried a command-line tool called [Lakshmi](https://github.com/sarvjeets/lakshmi), which was awesome but had no interface my wife and I could both use.

At some point I realized this complexity is why double-entry bookkeeping exists. Every dollar moves from one account to another. A transfer stops looking like spending, a paycheck splits into taxes, savings, and take-home, and the books either balance or they don’t. Plain-text accounting tools like [Beancount](https://beancount.github.io/), [hledger](https://hledger.org/), and Ledger keep these books in text files on your own machine. But double-entry is too manual for a typical household, including mine. It’s hard to understand, even for a data professional like me. I don’t have an accounting degree. We also have more than 1,000 transactions a year, so I never did it.

With LLMs, the tedium of double-entry can go to an AI. Double-entry also checks the AI’s work, because a wrong or missing entry leaves the books out of line with the bank statement.

## What I built

The books are a plain-text ledger under version control, so I can see every change the AI makes and undo it. I use Beancount. hledger or Ledger would work as well, and nothing in this post depends on the choice. A bank-feed service brings in transactions for a few dollars a month. Statements, receipts, and paystubs are filed and linked to the transactions they support. All the data lives locally on my machine and doesn’t leave except through an LLM or encrypted cloud backup.

Claude Code, an AI coding agent, does the bookkeeping. It reads and writes files and runs commands on my machine, which is all a plain-text ledger needs. I’ve written each recurring job down as a skill, a procedure Claude follows every time. Four of them do most of the work:

- One categorizes new transactions and matches receipts and order details to them, so an Amazon charge becomes the things we bought.
- One reads a PDF statement, files it, and reconciles the ledger against it.
- One updates the price of every holding, so the portfolio stays current.
- One compares the portfolio to my target allocation and proposes trades.

## My accountant, investment advisor, and tax advisor

A chatbot gives general advice, because it only knows what you type. Claude can read the ledger, so it knows what we own, earn, spend, and owe, and its answers come with our numbers and our unique circumstances (inferred from lots of other notes about our life).

As an accountant, Claude found a payroll mistake that had cost me over $2,400. It was checking our old tax returns against my paystubs when it noticed that my wife’s health insurance had been taxed as income on my paycheck. It helped me draft the note asking for a corrected W-2 to get that money back. It found subscriptions we didn’t use or could get for less and helped me deal with each one, which saves ~$100 a month. It also keeps an accurate balance sheet and income statement, so we can run the household like a business.

As an investment advisor, Claude helped us draft an investment policy statement for our family. It helped us build a model portfolio. Now, it suggests the specific trades that bring my portfolio back to its target allocation across every account, and it puts each asset class in the type of account where it’s taxed least ([the Bogleheads call this tax-efficient fund placement](https://www.bogleheads.org/wiki/Tax-efficient_fund_placement)). It spotted tax-loss harvesting opportunities that offset thousands in other gains. It recently wrote a financial assessment like the one an advisor charges thousands of dollars for. It is very good! That assessment showed where we were over- and underinsured. We cancelled a bad life insurance policy, bought a much better term policy, and right-sized our umbrella and home coverage.

As a tax advisor, Claude makes filing simpler, because every receipt, paycheck, and tax form is already in the system. During the year it estimates what we’ll owe, so I can adjust withholding or make an estimated payment. It also keeps a ledger of HSA-eligible expenses, so I can withdraw that money tax-free later.

## A normal month

I have this system pretty dialed in. What has most astounded me is how little time all these benefits take once it’s set up.

Every week I import transactions, which takes a few minutes. Between rules and Claude, the categories are right ~99% of the time, and Claude lists the ones it isn’t sure about for me to answer.

Once a month I download statements, drop them in an inbox folder, and run the reconciliation. My books are balanced within 15 minutes. Every statement gets checked against the ledger, so a gap in the feed shows up that month.

Once a quarter I run the rebalancer. It finds tax-loss harvesting opportunities and tells me where to put new cash. Once a year it helps me rebalance the whole portfolio, with specific trades that avoid expensive mistakes like realizing unnecessary taxable gains.

The system also flags unpaid bills, spending over budget, and transactions I didn’t expect. Whenever I want, I can ask how our spending is trending or where we should focus to save money.

## The trade-offs

Setup takes real work. An app connects to your accounts in an evening. This took me several sessions and a lot of tokens, and Claude made mistakes during the import. We kept at it until every account reconciled with its statements. Since then it’s been cheap, and I rarely get near my subscription’s limits.

Nothing comes polished. An app gives you a live feed and a good-looking dashboard on day one. Here you set up the feed yourself and don’t have Monarch’s Sankey chart.

You take a risk with apps, with professionals, and with cloud providers. Aggregator apps keep live connections to your accounts and years of history on their servers, and they can shut down, as Mint did. A financial advisor’s firm holds the same data in systems you can’t inspect. Here the risk moves to the model provider, which sees everything a session reads. I’m more comfortable with that because the books are local files. No app or advisor holds the whole picture, and if a tool disappears, the files still open in a text editor. Read the provider’s data policy and set its retention and training options before you start.

While the latest AI models seem to make few mistakes (a LOT fewer than I would), an AI can be wrong in ways that still balance. Reconciling against a statement catches a wrong amount or a missing entry. It doesn’t catch groceries filed as dining, so I still review what Claude isn’t sure about. I also had some situations, especially with investments, where Claude “cheated” and aggregated some tax lots, which made later harvesting a little messy. More recent models haven’t done this, and I’ve since added skills to prevent this from happening. The system will require continual refinement. On the other hand, you can expect it to get smarter as models do, too.

Statements, receipts, and emails are text someone else wrote, and an AI can mistake that text for instructions. A session that reads them shouldn’t be able to send anything or move money. I place every trade and make every payment myself. I never give login credentials to AI.

## How to set up your own system

I recommend building your system out in phases. You can also stop anytime you’re getting enough value. I happen to use Claude Code, but a tool like Codex would probably work too, as should any AI coding agent that can read and write files on your machine.

### Beginner: the accountant

1. Ask Claude to set up a plain-text ledger for your household. Beancount and hledger are both good choices. Give it this post for ideas.
2. Download transactions from your bank, or from an aggregator like Monarch, and have Claude import them. Initially, I pulled almost four years and spent too much time backfilling. The prior year, or even a few months, is a good start. Use a strong model for this first import, since that’s where Claude made its mistakes with mine.
3. Every month, download statements from your accounts and ask Claude to update and reconcile the ledger. Ask it to add balance assertions and not move on until the books match the statements. An assertion tells the ledger what a statement says an account held on a date, and the ledger stops with an error when its own total disagrees.
4. After you’ve done a job once, ask Claude to write the procedure down as a skill. Later sessions go faster and cost less. The skills for parsing statements helped me most. Write your own instead of downloading them, since other people’s can open security holes and probably won’t fit your finances anyway.
5. Ask about trends in your spending and which subscriptions could go.
6. If you back up to a cloud service and are concerned about security, have Claude help you encrypt the files first.
7. If you want dashboards, set up [Fava](https://beancount.github.io/fava/) for Beancount or hledger-web for hledger.

### Intermediate: the investment advisor

1. Download statements from your investment accounts and have Claude add the holdings to the ledger.
2. Ask Claude to review your investment policy statement, or to help you write one, and to build a model portfolio from it. If you’re new to investing, ask for a primer on the Bogleheads approach.
3. Ask Claude to suggest the specific trades that move you toward the model portfolio. I have it pull current quotes first, and I always place the trades myself.
4. On a regular cadence, maybe quarterly, ask whether you have any tax-loss harvesting opportunities to offset taxable gains. Rebalance on a regular rhythm too, like annually, the same way as step 3.
5. Ask Claude whether you’re saving enough and what you need to do to meet your longer-term financial goals.

### Advanced: the tax advisor

1. Add your paystubs and tax forms to the ledger, so withholding and deductions are in the books. Tracking gross pay and deductions adds some complexity to your books, so this is a trade-off.
2. Create an inbox folder for receipts. Every so often, ask Claude to file them and tag anything deductible or HSA-eligible.
3. Midyear, ask Claude to estimate your tax bill from the ledger and whether or not you need to adjust withholding or file estimated taxes.
4. When it’s time to file taxes, add your tax forms to the inbox. Ask Claude to help you file them, and to prepare the forms or all the numbers to send to your accountant (double-check them first).

## The app

In addition to the above, I built an app to provide a better view of our spending than Fava gave us. It grew to cover cash flow, net worth, the portfolio, taxes, and our plan.

If there is interest, I may open-source it.

You don’t need it to start. In fact, I’d probably recommend NOT building an app. Have Claude write you reports with charts instead and interact with those.

If you follow the steps above, I’m confident you can build a system that works as well as mine.

*This post describes what I do. It isn’t investment, tax, or legal advice.*
