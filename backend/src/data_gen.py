"""Generate a synthetic BrightCart support ticket dataset.

Each category has 30 different ticket wordings. Every template is filled with
random order numbers, products, amounts, and day counts. Bodies also get common
greeting and closing phrases so the classifier learns natural ticket text.

Category rules used for the labels (keep new templates on the same side):
- billing: charges, payments, invoices, coupons, EMI, wallet, cashback.
- technical: app, website, or device faults (crashes, errors, pairing, firmware).
- account: login, password, OTP, profile, email/phone change, security, deletion.
- shipping: delivery time, tracking, address for delivery, courier, delivery fees.
- returns: return, pickup, replacement, damaged/missing/wrong item, return refund.
- general: pre-sale questions, warranty, membership, bulk quotes, feedback.

Run: python -m src.data_gen
Output: data/tickets.csv with columns ticket_id, subject, body, category, priority
"""
import random

import pandas as pd

from src.config import TICKETS_CSV

PRODUCTS = [
    "wireless earbuds", "smart watch", "bluetooth speaker", "laptop stand",
    "fitness band", "power bank", "mechanical keyboard", "robot vacuum",
    "tablet cover", "phone charger", "smart bulb", "action camera",
]
AMOUNTS = ["Rs. 499", "Rs. 799", "Rs. 1,299", "Rs. 1,999", "Rs. 2,499", "Rs. 3,999", "Rs. 5,499", "Rs. 8,999"]
DAYS = ["2", "3", "4", "5", "6", "7", "10"]
NAMES = ["Aarav", "Priya", "Rohan", "Neha", "Vikram", "Sneha", "Karan", "Ananya", "Meera", "Arjun"]

BODY_PREFIXES = ["", "Hi team, ", "Hello, ", "Hi, ", "Hello support, ", "Hey, ", "Dear support team, "]
BODY_SUFFIXES = [
    "", "", " Thanks.", " Please help.", " Thanks in advance.",
    " Waiting for your reply.", " Kindly look into this.", " Please reply soon.",
]

# (subject, body, priority)
TEMPLATES = {
    "billing": [
        ("Double charged on my card for order {order}", "Hi, my bank statement shows two charges of {amount} for order {order}. Please check and refund the extra amount.", "high"),
        ("Charged twice for {product}", "I paid {amount} with my card for {product} and the amount was deducted two times. Order {order}. Please help urgently.", "urgent"),
        ("Payment failed but money deducted", "My UPI payment of {amount} failed on the checkout page but money left my account. Order {order}. When will I get the refund?", "high"),
        ("Coupon code not applying on {product}", "I tried to apply coupon SAVE10 on {product} worth {amount} but it says invalid. The offer is still active. Please help.", "low"),
        ("Need GST invoice for order {order}", "Please send me a GST invoice for my company for order {order} with the GSTIN I entered at checkout.", "low"),
        ("EMI not showing at payment page", "I want to pay {amount} for {product} using credit card EMI but EMI options are not showing. Please check.", "medium"),
        ("Wallet cashback not received", "I was promised 5% wallet cashback on order {order} of {amount}. It has been {days} days and the cashback is missing.", "medium"),
        ("Refund of extra charge not received", "I was charged {amount} for order {order} even though the bill was lower. You agreed to refund the extra amount {days} days ago but it has not come.", "high"),
        ("Cash on delivery handling fee question", "Why was I charged Rs. 25 handling fee on order {order}? The order was {amount}. Please explain the fee.", "low"),
        ("Need invoice copy for {order}", "I cannot find the invoice for order {order}. Please email a copy of the invoice.", "low"),
        ("Amount debited but order not created", "I paid {amount} for {product} via net banking. Money was debited but no order was created. It has been {days} days. Please refund.", "high"),
        ("Wrong amount charged for order {order}", "The order total was {amount} but my card was charged more. Please check the bill and refund the difference.", "high"),
        ("Coupon SAVE20 shows expired but the offer is live", "I am trying to use coupon SAVE20 on {product}. The banner says the offer is live but checkout says the code has expired. Please fix the coupon.", "low"),
        ("Two payments for one order on UPI", "My UPI app shows two successful payments of {amount} for the same order {order}. Please refund one payment.", "high"),
        ("GST invoice has the wrong company name", "The GST invoice for order {order} has my old company name and wrong GSTIN. Please correct it and send a new invoice.", "medium"),
        ("Debit card rejected on the payment page", "My debit card is rejected on the payment page for order {order} {days} times, but the same card works on other sites. Please help.", "high"),
        ("Wallet balance deducted twice", "My BrightCart wallet was reduced by {amount} two times for order {order}, but only one order was placed. Please return the extra balance.", "high"),
        ("Cashback not credited to wallet", "The offer said 5% cashback to wallet on order {order}, but my wallet still shows the old balance after {days} days.", "medium"),
        ("Refund of cancelled order payment not received", "I cancelled order {order} before it shipped and was told the payment of {amount} would return in 3 days. Nothing has come after {days} days.", "high"),
        ("EMI interest amount looks wrong", "The EMI plan for {product} in order {order} shows interest of {amount}. The bank advertises a lower rate. Please check the EMI breakup.", "medium"),
        ("Promo code applied but discount missing on bill", "Checkout accepted promo code FEST10 on order {order}, but the invoice shows the full amount {amount} with no discount. Please correct the bill.", "medium"),
        ("Invoice shows extra delivery fee", "Order {order} shows free delivery on the product page, but the invoice adds a delivery fee of Rs. 99. Please remove the extra charge.", "medium"),
        ("Charged for BrightCart Plus that I never joined", "My card was charged Rs. 499 for a BrightCart Plus renewal. I never subscribed to Plus. Please cancel it and refund the amount.", "high"),
        ("Money left my account but the order was not placed", "I paid {amount} for {product} on the app. The money was deducted from my account, but the cart still shows the item and no order exists.", "high"),
        ("Coupon works on website but not in app", "Promo code WELCOME50 works on the website but the app says coupon not valid for {product} worth {amount}. Please help me use it.", "low"),
        ("Need GSTIN added to my invoice", "I forgot to add my company GSTIN while placing order {order}. Can you add it and reissue the tax invoice?", "low"),
        ("Payment page shows wrong total at checkout", "The cart total is {amount} but the payment page asks for a higher amount. Order {order}. Please check the final price before I pay.", "medium"),
        ("Card charged in a foreign currency", "My card statement shows the charge for order {order} in USD instead of rupees. Why was I charged in another currency?", "medium"),
        ("Wallet top-up not added", "I added {amount} to my BrightCart wallet using UPI. The money was debited from my bank but my wallet balance is still the same.", "high"),
        ("Request for refund of duplicate payment", "By mistake I paid twice for order {order} and both payments of {amount} went through. Please refund the duplicate payment quickly.", "high"),
    ],
    "technical": [
        ("BrightCart app crashes on opening", "The app closes right after I open it on my phone. I am on the latest version. Order {order} is pending. Please help me urgently.", "high"),
        ("Website not loading on my browser", "The product page for {product} stays blank and does not load. I tried Chrome and Edge. Please fix it.", "medium"),
        ("Product page images not loading", "The photos of {product} on the website never load. I only see grey boxes on the product page. Please fix the website.", "low"),
        ("Payment page keeps timing out", "I am trying to buy {product} for {amount} but the payment page times out every time I press pay. Please help.", "high"),
        ("My {product} will not turn on", "I received {product} yesterday from order {order}. It does not turn on after charging for 30 minutes. Please replace it.", "high"),
        ("Bluetooth pairing problem with {product}", "My phone cannot find {product} in Bluetooth settings. I tried restarting but pairing fails. Order {order}.", "medium"),
        ("Error code E-503 on checkout", "I get error code E-503 every time I try to place order {order}. Please tell me how to fix it.", "medium"),
        ("Tracking page shows blank screen", "The tracking page for order {order} opens but shows a blank screen. Please check where my {product} is.", "medium"),
        ("App is very slow after update", "After the latest update the BrightCart app is very slow and freezes on the orders page. Please fix this soon.", "low"),
        ("Cannot upload photo for return request", "When I try to upload a photo for my return on order {order}, the upload fails again and again. Please help.", "medium"),
        ("Product firmware update failed", "{product} from order {order} failed its firmware update and now shows a red light. I need help urgently.", "urgent"),
        ("Checkout page shows error when I select wallet balance", "When I choose wallet balance at checkout for order {order}, the page shows error E-207 and the payment does not go through.", "medium"),
        ("App does not open on my Android phone after update", "After installing the new BrightCart update on my Android phone, the app stops responding at the splash screen and closes.", "high"),
        ("Screen goes white when I open a product on Safari", "On Safari the product page for {product} turns fully white and nothing loads. It works in other browsers.", "medium"),
        ("Bluetooth speaker disconnects every few minutes", "My {product} connects to my phone and then disconnects after two minutes. I already reset it once.", "medium"),
        ("Smart watch shows wrong time and step count", "The time on my {product} is off by 3 hours and the step count jumps to 40,000 even when I sit all day.", "medium"),
        ("Robot vacuum keeps spinning in one place", "My {product} keeps turning in the same spot and does not clean the room. It also beeps three times and stops.", "high"),
        ("Power bank is not charging my phone", "My {product} shows four lights but it does not charge my phone at all. I tried two different cables.", "medium"),
        ("Fitness band screen is frozen", "The screen of my {product} is frozen on the clock face and no button works. Long pressing the side button does nothing.", "medium"),
        ("Website shows 404 page for my order history", "When I click My Orders on the website, it opens a 404 not found page. I cannot see order {order}.", "medium"),
        ("Keyboard keys are not working properly", "Some keys on my {product} do not register presses and the space bar repeats letters on its own.", "medium"),
        ("QR code on the product box will not scan in the app", "The BrightCart app cannot scan the QR code inside the {product} box. The camera opens but nothing gets detected.", "low"),
        ("Smart bulb does not connect to Wi-Fi", "My {product} does not connect to my home Wi-Fi during setup. The app keeps asking me to retry the connection.", "medium"),
        ("Checkout button does nothing when clicked", "On the checkout page the Place Order button does nothing when I tap it. No error and no order is created.", "high"),
        ("App shows old order status even after refresh", "The app still shows my order {order} as Processing even after I refresh. The website shows the correct status.", "low"),
        ("Live chat window does not open on the website", "The chat icon on the website opens an empty grey window and never loads the chat. I tried two browsers.", "low"),
        ("Product photos are blurred and will not zoom", "The images on the {product} page are very blurred and the zoom button does not work.", "low"),
        ("Error 'Something went wrong' on the wishlist page", "Every time I open my wishlist, the site shows 'Something went wrong' and asks me to reload the page.", "medium"),
        ("Device app says device offline even when connected", "The BrightCart app says my {product} is offline, but it is connected to Wi-Fi and works from its own buttons.", "medium"),
        ("Tracking link in email opens an error page", "The Track Order link in the email for order {order} opens an error page. Please fix the tracking link.", "medium"),
    ],
    "account": [
        ("Cannot reset my password", "I clicked Forgot Password but the reset link does not work and it expires quickly. Please help me get back into my account.", "high"),
        ("Account locked after failed login attempts", "My account is locked because I entered the wrong password {days} times. I need to unlock it urgently to place an order.", "urgent"),
        ("Need to change my registered email", "I want to change my login email to my new email address. I no longer use the old one. Please tell me the steps.", "medium"),
        ("Someone placed an order on my account", "I see an order of {amount} for {product} in my account that I did not place. Please cancel it and secure my account now.", "urgent"),
        ("Not able to update my phone number", "I changed my mobile number and cannot update it in Account Settings. The OTP goes to the old number. Please help.", "high"),
        ("How do I delete my BrightCart account", "I want to close and delete my account. Please tell me how to do it and what happens to my data.", "low"),
        ("Two step verification not working", "I turned on two step verification but I do not get the OTP on my authenticator app. Please help me turn it off.", "medium"),
        ("Account hacked, please block it", "Someone logged into my account and changed my address. Please block my account immediately.", "urgent"),
        ("How to enable two step verification", "Please tell me how to enable two step verification in Account Settings for better security.", "low"),
        ("Profile name is wrong", "My name is spelled wrong in my profile. How can I correct it? Order {order}.", "low"),
        ("Delete saved address", "I cannot remove an old delivery address from my saved addresses. Please help.", "low"),
        ("Login with new phone", "I switched to a new phone and now I cannot log in because the OTP goes to my old number. Please help.", "medium"),
        ("OTP not received during login", "I am trying to log in but the OTP never comes to my registered mobile number. I tried {days} times. Please help.", "high"),
        ("Password reset email never arrives", "I click Forgot Password and the page says email sent, but no reset email arrives in my inbox or spam folder. I cannot log in.", "high"),
        ("Change my name after marriage on my account", "My surname changed after marriage. How do I update the name on my account and on future invoices?", "low"),
        ("Unable to add a new delivery address", "The Add Address button in my account is greyed out and my new flat address is not saved. Please help me update it.", "medium"),
        ("How do I log out from all devices?", "I used a friend's laptop to shop and forgot to log out. How can I sign out of my BrightCart account on all devices?", "low"),
        ("Saved addresses show someone else's address", "My saved addresses list has a house in another city that I never added. Please remove it and secure my login.", "urgent"),
        ("Email verification link expired", "The verification link you sent to my email has expired. Please send a new link so I can verify my account.", "medium"),
        ("Need to update date of birth in my profile", "My date of birth in the profile is wrong and the field is locked. Please change it for birthday offers.", "low"),
        ("OTP goes to my old phone number", "My login OTP still goes to my old phone number which I lost. I cannot log in to change it. Please help urgently.", "high"),
        ("Password reset link expired before I could use it", "I requested a password reset but the link expired before I could open it. Please send a fresh reset link to my email.", "medium"),
        ("Suspicious login email from another city", "I received an email about a login from another city that was not me. Please lock the account and check for changes.", "urgent"),
        ("Old SIM is lost, cannot get login OTP", "I lost my phone and the old SIM. I cannot receive the OTP to log in to my account. What can I do to verify myself?", "high"),
        ("Need to merge two BrightCart accounts", "I have two accounts with different emails and want to merge my orders into one. Is that possible?", "low"),
        ("Cannot set up two-factor authentication, QR code invalid", "The QR code shown in Account Settings for two-factor authentication is not accepted by my authenticator app.", "medium"),
        ("Remove old phone number from my account", "My old number is still listed as the contact number. Please help me remove it and keep only the new one.", "medium"),
        ("Username change request", "I want to change my BrightCart username from my old nickname to my real name. How can I do that?", "low"),
        ("Email has a typo, cannot verify account", "I signed up with an email address that has a spelling mistake. The verification email never reaches me. Please correct my email.", "medium"),
        ("Account deactivated by mistake, please reactivate", "My account was deactivated by mistake after a failed login. Please reactivate it so I can see my orders.", "high"),
    ],
    "shipping": [
        ("Order {order} is late by {days} days", "My order {order} for {product} was supposed to arrive {days} days ago. The tracking has not moved. Please tell me where it is.", "high"),
        ("Wrong delivery address on order {order}", "I noticed my order {order} has an old address. Please change the address to my current one before it ships.", "high"),
        ("Package delivered to wrong house", "Tracking says order {order} was delivered but I never got it. The photo shows another house. Please help urgently.", "urgent"),
        ("Shipping charges too high", "I was charged Rs. 99 delivery fee for order {order} of {amount}. I am a Plus member and delivery should be free.", "medium"),
        ("Change delivery date for {order}", "Can I change the delivery date of order {order} to next week? I will be out of town.", "low"),
        ("International shipping available?", "Do you deliver to Dubai? I want to order {product} and send it to my family there.", "low"),
        ("Order still not dispatched", "I placed order {order} for {product} two days ago and it still shows Processing. When will it ship?", "medium"),
        ("Courier says address incomplete", "The courier called and said my address for order {order} is incomplete. How do I update it?", "high"),
        ("Need express delivery for {product}", "I need {product} in 2 days. Is express delivery available for pincode 411001? Order {order}.", "medium"),
        ("Parcel returned to warehouse", "The courier returned my parcel for order {order} without contacting me. Please resend it or refund the amount.", "high"),
        ("Delivery person did not come", "I waited all day but no one came for delivery of order {order}. Tracking says out for delivery since morning.", "medium"),
        ("Can I pick up from store?", "Is there a shop or pickup point near Pune where I can pick up order {order}?", "low"),
        ("Where is my parcel? Tracking not updated for {days} days", "The tracking page for order {order} has shown the same status for {days} days. Where is my {product} now?", "high"),
        ("Please deliver to a different address before dispatch", "Order {order} is not shipped yet. I moved to a new flat. Can you send it to my new address instead?", "high"),
        ("Courier asked for OTP at delivery but I did not get it", "The delivery person says he needs an OTP to hand over order {order}, but I never received any OTP message.", "medium"),
        ("Order marked delivered but nothing arrived", "The tracking for order {order} says delivered yesterday, but no parcel came to my house and there is no photo missing.", "urgent"),
        ("Need delivery by Saturday for a birthday gift", "Order {order} is a birthday gift for Saturday. Can you make sure it arrives before Saturday evening?", "medium"),
        ("Shipping to two addresses, can I split my order", "My order {order} has {product} and a phone case. Can you ship them to two different addresses?", "low"),
        ("Package is stuck at the local hub", "Tracking shows my parcel for order {order} at the local hub for {days} days. Please contact the courier.", "medium"),
        ("Courier needs my new phone number for delivery", "The courier cannot reach me on the old number for order {order}. Please share my new contact number with the delivery team.", "medium"),
        ("Do you deliver on Sundays?", "My order {order} is scheduled for Sunday. Do your delivery partners work on Sundays?", "low"),
        ("Delivery attempt failed, what next?", "The courier says a delivery was attempted for order {order} but no one was home. How do I reschedule the delivery?", "medium"),
        ("Order shipped to my old address after I moved", "I updated my address but order {order} was still sent to my old flat. Please redirect it to my new address.", "high"),
        ("Tracking number not working on courier site", "The courier tracking number for order {order} shows no record on their website. Please share the correct tracking number.", "medium"),
        ("Why do I pay delivery charges on small orders?", "Why is there a delivery fee on my {amount} order? Is there a minimum amount for free delivery?", "low"),
        ("Can delivery be made to my office address?", "I am not home during the day. Can order {order} be delivered to my office address instead?", "low"),
        ("Courier left the parcel at the gate without calling", "The courier left my parcel for order {order} at the gate and did not call me. Luckily I found it, but please instruct them.", "medium"),
        ("How long does standard delivery take to Bangalore?", "I want to order {product} to Bangalore. How many days does standard delivery take to pincode 560001?", "low"),
        ("Order shows delivered before the delivery date", "The tracking for order {order} says delivered, but the delivery date is tomorrow and I have not received anything.", "medium"),
        ("Need to delay delivery by one week", "I will be travelling. Can you hold order {order} and deliver it after {days} days?", "low"),
    ],
    "returns": [
        ("I want to return {product}", "I received {product} from order {order} and it does not match the description. I want to return it within the 7 day window.", "medium"),
        ("Return pickup not scheduled", "I raised a return for {product} from order {order} {days} days ago but the pickup has not been scheduled. Please help.", "high"),
        ("Received damaged {product}", "My order {order} arrived today and the {product} is cracked. I have photos. I want a replacement urgently.", "urgent"),
        ("Refund still not credited after {days} days", "My return for order {order} was picked up {days} days ago but the refund of {amount} is still not credited. Please check.", "high"),
        ("How do I start a return?", "I want to return {product} from order {order}. What is the process and how many days do I have?", "low"),
        ("Exchange for a different model", "I ordered {product} from {order} but I want to exchange it for another model. Is exchange possible?", "medium"),
        ("Item missing from package", "Order {order} was delivered today but {product} is missing from the box. Please send it or refund the amount.", "urgent"),
        ("Personal care item return rejected", "My return for order {order} was rejected saying personal care items cannot be returned. The item is defective. Please help.", "medium"),
        ("Refund to bank account for COD order", "I paid cash on delivery for order {order}. My return is done but I have not received the refund in my bank account.", "high"),
        ("Return window expiring tomorrow", "I received {product} from order {order} and I need to return it before the window closes tomorrow. Please guide me fast.", "urgent"),
        ("Wrong color delivered", "I ordered a black {product} in order {order} but got blue. I want the correct color or a refund.", "medium"),
        ("Returned item not picked up again", "The pickup person did not arrive on the scheduled day for order {order} return. Please reschedule the pickup.", "medium"),
        ("Received a different product than I ordered", "I ordered {product} in order {order} but the box contains a tablet cover. Please arrange a return and send the right item.", "high"),
        ("Box was empty, nothing inside", "The parcel for order {order} arrived sealed but there is nothing inside the box. Please refund or resend my {product} urgently.", "urgent"),
        ("Return approved but pickup person has not come", "My return for order {order} was approved {days} days ago. No one has come to collect the parcel yet. Please schedule the pickup.", "high"),
        ("Want to return unopened {product}", "I bought {product} from order {order} as a gift but it is not needed. The box is still sealed. Can I return it?", "low"),
        ("Replacement not shipped yet", "You approved a replacement for {product} from order {order} {days} days ago, but no new parcel has shipped.", "medium"),
        ("Refund amount is less than I paid", "I paid {amount} for order {order} but the refund credited to my account is lower. Please check the refund amount.", "high"),
        ("Can I return a product after 7 days?", "I was travelling and missed the return window for {product} from order {order}. Can I still return it after 8 days?", "low"),
        ("Return pickup address needs to be changed", "The pickup for my return of order {order} is scheduled at my old address. Can I change it to my current address?", "medium"),
        ("Received {product} with a scratch", "The {product} in order {order} has a long scratch on the front. I opened the box today. Please exchange it.", "medium"),
        ("Return label not received in email", "I started a return for order {order} and the app says label sent, but no return label email has arrived.", "medium"),
        ("Wrong item in exchange parcel", "I sent {product} for exchange from order {order}, but the replacement parcel has a phone charger inside.", "high"),
        ("Return marked completed but pickup never happened", "The app shows my return for order {order} as completed. No pickup person ever came and the item is still with me.", "high"),
        ("Need refund back to the gift card used", "I paid for order {order} using a BrightCart gift card. Please send the refund of {amount} back to the same gift card.", "medium"),
        ("Damaged item, I want a refund not a replacement", "My {product} from order {order} arrived broken. I do not want a replacement. Please give me a full refund.", "high"),
        ("Exchange size not available, want refund", "The exchange size for {product} from order {order} is out of stock. I would like a refund instead.", "medium"),
        ("Cable missing from the box", "Order {order} arrived without the charging cable that should be in the {product} box. Please send the missing accessory.", "medium"),
        ("Return window passed because delivery was late", "My order {order} arrived {days} days late and now the return window for {product} is already closed. Please allow the return.", "high"),
        ("Received a used item instead of a new one", "The {product} in order {order} has fingerprints and a used screen guard. I paid for a new item. Please replace or refund it.", "high"),
    ],
    "general": [
        ("Warranty question for {product}", "How long is the warranty on {product}? Also tell me what BrightCart Care covers.", "low"),
        ("Question about BrightCart Plus", "What are the benefits of BrightCart Plus membership and how much does it cost per year?", "low"),
        ("Price dropped after my order", "I bought {product} for {amount} yesterday in order {order} and today the price is lower. Can I get the price difference?", "medium"),
        ("Bulk order enquiry", "I need 25 units of {product} for my company. Please share a quote and GST invoice details.", "medium"),
        ("How does price match work?", "I found {product} cheaper on another website. Do you offer a price match for order {order}?", "low"),
        ("Want to cancel BrightCart Plus", "I want to cancel my BrightCart Plus auto-renewal. Please tell me the steps.", "low"),
        ("Do you have a mobile app?", "Is there a BrightCart app for iPhone? Where can I download it?", "low"),
        ("Product manual request", "Please send me the user manual for {product} that I purchased in order {order}.", "low"),
        ("Gift card balance check", "How can I check the balance of my BrightCart gift card?", "low"),
        ("Do you sell in stores?", "Do you have any physical stores in Mumbai? I want to see {product} before buying.", "low"),
        ("Wholesale pricing for 10 units", "We want to buy 10 units of {product} for our office. Is there a discount for bulk orders?", "medium"),
        ("Feedback about support experience", "I want to share feedback about your support team. Where can I send it?", "low"),
        ("Does {product} come with a carry pouch?", "I am planning to buy {product}. Does the box include a carry pouch and a charging cable?", "low"),
        ("How do I earn reward points?", "Please explain how reward points work on BrightCart and how I can redeem them.", "low"),
        ("Is {product} compatible with iPhone?", "Before I buy {product}, can you confirm it works with iPhone 15 and the latest iOS?", "low"),
        ("Partnership or reseller enquiry", "Our shop wants to become a reseller of BrightCart products. Who should we contact for a partnership?", "medium"),
        ("Do you offer a student discount?", "I am a college student. Does BrightCart give any student discount or education pricing?", "low"),
        ("When will {product} be back in stock?", "The {product} page says out of stock. When will it be available again?", "low"),
        ("Do you offer gift wrapping?", "Can I add gift wrapping and a message card to an order of {product}?", "low"),
        ("Press enquiry about BrightCart", "I am a journalist and want to write about BrightCart. Who is the right person to talk to?", "low"),
        ("How can I contact customer care by phone?", "What is the customer care phone number and what are the working hours?", "low"),
        ("Request for donation for a college event", "We are organising a college tech event and would like BrightCart to sponsor a prize. How do we apply?", "low"),
        ("Can I pre-order an upcoming product?", "Is it possible to pre-order the new {product} before its launch date?", "low"),
        ("How do I apply for a job at BrightCart?", "I saw an opening on your careers page. Where should I send my resume?", "low"),
        ("Bulk gifting order for 40 employees", "Our company wants to gift {product} to 40 employees. Can you handle bulk gifting with individual addresses?", "medium"),
        ("What is the difference between the standard and pro model?", "I want to know the difference between the standard and pro version of {product} before ordering.", "low"),
        ("Affiliate program details", "Do you have an affiliate or influencer program? How does commission work?", "low"),
        ("Gift card expired, can it be reissued?", "My BrightCart gift card expired last month with Rs. 500 unused. Can the amount be reissued?", "low"),
        ("Do you sponsor events or collaborations?", "We run a community tech meetup and would like to collaborate with BrightCart. Who can I talk to?", "low"),
        ("Cleaning and care tips for {product}", "How should I clean and store {product} to keep it in good condition?", "low"),
    ],
}


URGENT_TONE = [
  "This is urgent, please help now.",
  "Please act on this immediately.",
  "I need this fixed right away.",
  "Urgent: please respond today.",
  "This is an emergency for me.",
  "Please resolve this urgently.",
  "I need help right now.",
  "Please reply as soon as possible.",
  "This cannot wait, please fix it now.",
]
HIGH_TONE = [
  "It has been {days} days and it is still not fixed.",
  "Please resolve this soon.",
  "I have waited {days} days with no result.",
  "This problem is still not resolved.",
  "The issue is still pending and blocking me.",
  "I need a quick solution.",
  "My order is still stuck and not moving.",
  "This has failed again and again.",
  "I already contacted you {days} days ago and nothing happened.",
]
MEDIUM_TONE = [
  "Please look into this.",
  "Please check and reply.",
  "Can you help with this?",
  "Please check and let me know.",
  "Kindly look into this request.",
]
LOW_TONE = [
  "No hurry, just asking.",
  "Whenever you get time.",
  "Just want to know before I order.",
  "Thanks, no rush.",
  "Just curious and planning to buy.",
  "I only want to know how this works.",
  "No pressure, just a question.",
]

def _decorate_body(rng: random.Random, body: str, priority: str, days: str) -> str:
    """Add greeting, closing, and an urgency phrase that matches the ticket priority."""
    text = body
    if rng.random() < 0.35:
        text = rng.choice(BODY_PREFIXES).strip()
        text = f"{text} {body[0].lower() + body[1:]}" if text else body
    if rng.random() < 0.35:
        text = f"{text}{rng.choice(BODY_SUFFIXES)}"
    pools = {
        "urgent": URGENT_TONE,
        "high": HIGH_TONE,
        "medium": MEDIUM_TONE,
        "low": LOW_TONE,
    }
    pool = pools.get(priority)
    if pool and rng.random() < 0.7:
        text = f"{text} {rng.choice(pool).format(days=days)}"
    return text.strip()


def generate(n_per_template: int = 1, seed: int = 42) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    tid = 1001
    for category, templates in TEMPLATES.items():
        for _ in range(n_per_template):
            for subject, body, priority in templates:
                slots = {
                    "order": f"BC-{rng.randint(10000, 99999)}",
                    "product": rng.choice(PRODUCTS),
                    "amount": rng.choice(AMOUNTS),
                    "days": rng.choice(DAYS),
                }
                rows.append({
                    "ticket_id": f"T{tid}",
                    "subject": subject.format(**slots),
                    "body": _decorate_body(rng, body.format(**slots), priority, slots["days"]),
                    "category": category,
                    "priority": priority,
                })
                tid += 1
    df = pd.DataFrame(rows)
    return df.sample(frac=1, random_state=seed).reset_index(drop=True)


def main():
    df = generate(n_per_template=9, seed=42)
    TICKETS_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(TICKETS_CSV, index=False)
    print(f"Wrote {len(df)} tickets -> {TICKETS_CSV}")
    print(df["category"].value_counts().to_dict())
    print(df["priority"].value_counts().to_dict())


if __name__ == "__main__":
    main()
