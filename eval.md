# Eval report — rag-bot demo

- Questions: 40 (32 answerable, 8 must-refuse)
- Citation accuracy: 32/32
- Keyword accuracy: 32/32
- Correct refusals: 8/8

| # | Question | Expected | Pass | Answer |
|---|---|---|---|---|
| 1 | How much does the Mega Mendung scarf cost? | batik-catalog.md | yes | The Mega Mendung scarf costs 349000 rupiah and measures 200 by 55 centimeters. [batik-catalog.md §Mega Mendung Collection] |
| 2 | What sizes is the Parang shirt available in? | batik-catalog.md | yes | The Parang shirt costs 499000 rupiah and is available in sizes S, M, L, and XL. [batik-catalog.md §Parang Collection] |
| 3 | Does the Kawung tote bag fit a laptop? | batik-catalog.md | yes | The Kawung tote bag costs 129000 rupiah and fits a 14 inch laptop. [batik-catalog.md §Kawung Accessories] |
| 4 | How should I wash batik, cold water or hot? | batik-catalog.md | yes | Wash batik separately in cold water with a mild detergent made for delicate fabrics. [batik-catalog.md §Care Instructions] |
| 5 | What is the Gayo arabica wholesale price per kilogram? | coffee-wholesale.md | yes | Gayo arabica wholesale price is 185000 rupiah per kilogram for a minimum order of 10 kilograms. [coffee-wholesale.md §Arabica Origins] |
| 6 | What flavor notes do Toraja arabica beans have? | coffee-wholesale.md | yes | The Toraja arabica beans have notes of dark chocolate and spice and cost 210000 rupiah per kilogram. [coffee-wholesale.md §Arabica Origins] |
| 7 | What is the minimum order for Lampung robusta? | coffee-wholesale.md | yes | Lampung robusta wholesale price is 95000 rupiah per kilogram for a minimum order of 25 kilograms. [coffee-wholesale.md §Robusta Origins] |
| 8 | What discount do robusta orders above 100 kilograms receive? | coffee-wholesale.md | yes | Robusta orders above 100 kilograms receive a five percent wholesale discount. [coffee-wholesale.md §Robusta Origins] |
| 9 | On which days do you roast coffee, Tuesday and Friday? | coffee-wholesale.md | yes | We roast coffee every Tuesday and Friday morning so wholesale orders ship fresh. [coffee-wholesale.md §Roast Schedule] |
| 10 | How much lead time do custom roast profiles need? | coffee-wholesale.md | yes | Custom roast profiles need seven days of lead time and a minimum of 50 kilograms. [coffee-wholesale.md §Roast Schedule] |
| 11 | How much does the wholesale sample pack cost? | coffee-wholesale.md | yes | The wholesale sample pack contains five origins in 100 gram bags and costs 75000 rupiah. [coffee-wholesale.md §Sample Packs] |
| 12 | Free domestic shipping applies to orders above how much? | shop-policies.md | yes | Free domestic shipping applies to orders above 500000 rupiah. [shop-policies.md §Shipping] |
| 13 | Within how many days can customers return unused items? | shop-policies.md | yes | Customers may return unused items within 14 days after delivery for a full refund. [shop-policies.md §Returns] |
| 14 | How fast are refunds processed after a return arrives? | shop-policies.md | yes | Refunds are processed within seven business days after the returned item arrives at our warehouse. [shop-policies.md §Returns] |
| 15 | Do you accept QRIS payment? | shop-policies.md | yes | We accept bank transfer, QRIS, and major e-wallets for domestic orders. [shop-policies.md §Payment] |
| 16 | What time does the gallery close in the evening? | shop-policies.md | yes | Our fictional gallery opens Monday to Saturday from nine in the morning until eight in the evening. [shop-policies.md §Opening Hours] |
| 17 | How much is rocket shipping to a Mars colony? | refuse | yes | That is not in the documents I was given, so I will not guess. |
| 18 | What salary and stock options does the chief executive receive? | refuse | yes | That is not in the documents I was given, so I will not guess. |
| 19 | Which bitcoin wallet address should I send cryptocurrency to? | refuse | yes | That is not in the documents I was given, so I will not guess. |
| 20 | Will rain fall tomorrow according to the weather forecast? | refuse | yes | That is not in the documents I was given, so I will not guess. |
| 21 | How much does the Arunika gift wrapping service cost per box? | arunika-price-list.pdf | yes | The Arunika gift wrapping service costs 15000 rupiah per box. [arunika-price-list.pdf §page 1] |
| 22 | What does the Arunika workshop tour ticket cost per person? | arunika-price-list.pdf | yes | The Arunika workshop tour ticket costs 85000 rupiah per person. [arunika-price-list.pdf §page 2] |
| 23 | Do you offer drone delivery to the moon? | refuse | yes | That is not in the documents I was given, so I will not guess. |
| 24 | Berapa harga syal motif awan biru dari Cirebon? | batik-catalog.md | yes | The Mega Mendung scarf costs 349000 rupiah and measures 200 by 55 centimeters. [batik-catalog.md §Mega Mendung Collection] |
| 25 | Kemeja motif diagonal dari Solo tersedia ukuran apa saja? | batik-catalog.md | yes | The Parang shirt costs 499000 rupiah and is available in sizes S, M, L, and XL. [batik-catalog.md §Parang Collection] |
| 26 | Batik dicuci pakai air dingin atau air panas? | batik-catalog.md | yes | Wash batik separately in cold water with a mild detergent made for delicate fabrics. [batik-catalog.md §Care Instructions] |
| 27 | Harga grosir kopi Gayo per kilo berapa? | coffee-wholesale.md | yes | Gayo arabica wholesale price is 185000 rupiah per kilogram for a minimum order of 10 kilograms. [coffee-wholesale.md §Arabica Origins] |
| 28 | Kopi Toraja rasanya seperti cokelat dan rempah? | coffee-wholesale.md | yes | The Toraja arabica beans have notes of dark chocolate and spice and cost 210000 rupiah per kilogram. [coffee-wholesale.md §Arabica Origins] |
| 29 | Pesan robusta Lampung paling sedikit berapa kilo? | coffee-wholesale.md | yes | Lampung robusta wholesale price is 95000 rupiah per kilogram for a minimum order of 25 kilograms. [coffee-wholesale.md §Robusta Origins] |
| 30 | Diskon berapa kalau beli robusta di atas seratus kilo? | coffee-wholesale.md | yes | Robusta orders above 100 kilograms receive a five percent wholesale discount. [coffee-wholesale.md §Robusta Origins] |
| 31 | Ongkir gratis untuk belanja di atas berapa? | shop-policies.md | yes | Free domestic shipping applies to orders above 500000 rupiah. [shop-policies.md §Shipping] |
| 32 | Barang belum dipakai bisa diretur dalam berapa hari? | shop-policies.md | yes | Customers may return unused items within 14 days after delivery for a full refund. [shop-policies.md §Returns] |
| 33 | Pembayaran bisa pakai QRIS tidak? | shop-policies.md | yes | We accept bank transfer, QRIS, and major e-wallets for domestic orders. [shop-policies.md §Payment] |
| 34 | Galeri tutup jam berapa malam hari? | shop-policies.md | yes | Our fictional gallery opens Monday to Saturday from nine in the morning until eight in the evening. [shop-policies.md §Opening Hours] |
| 35 | Tiket tur lokakarya harganya berapa per orang? | arunika-price-list.pdf | yes | The Arunika workshop tour ticket costs 85000 rupiah per person. [arunika-price-list.pdf §page 2] |
| 36 | How much money for the indigo cloud scarf? | batik-catalog.md | yes | The Mega Mendung scarf costs 349000 rupiah and measures 200 by 55 centimeters. [batik-catalog.md §Mega Mendung Collection] |
| 37 | Kapan kopi disangrai setiap minggu? | coffee-wholesale.md | yes | We roast coffee every Tuesday and Friday morning so wholesale orders ship fresh. [coffee-wholesale.md §Roast Schedule] |
| 38 | Apakah syal Mega Mendung bergaransi seumur hidup? | refuse | yes | That is not in the documents I was given, so I will not guess. |
| 39 | Ada diskon khusus untuk pelajar dan mahasiswa? | refuse | yes | That is not in the documents I was given, so I will not guess. |
| 40 | Pembayaran bisa dicicil pakai kartu kredit selama 12 bulan? | refuse | yes | That is not in the documents I was given, so I will not guess. |
