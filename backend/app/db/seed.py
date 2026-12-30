from datetime import date

from app.core.security import hash_password


GENRES = [
    "Action",
    "Adventure",
    "Animation",
    "Biography",
    "Comedy",
    "Crime",
    "Drama",
    "Fantasy",
    "History",
    "Horror",
    "Mystery",
    "Romance",
    "Sci-Fi",
    "Thriller",
    "War",
    "Western",
    "Film-Noir",
]

DIRECTORS = [
    ("Christopher Nolan", "1970-07-30"),
    ("Denis Villeneuve", "1967-10-03"),
    ("Martin Scorsese", "1942-11-17"),
    ("Quentin Tarantino", "1963-03-27"),
    ("David Fincher", "1962-08-28"),
    ("Francis Ford Coppola", "1939-04-07"),
    ("Stanley Kubrick", "1928-07-26"),
    ("Ridley Scott", "1937-11-30"),
    ("Steven Spielberg", "1946-12-18"),
    ("James Cameron", "1954-08-16"),
    ("Peter Jackson", "1961-10-31"),
    ("Bong Joon-ho", "1969-09-14"),
    ("Jordan Peele", "1979-02-21"),
    ("Greta Gerwig", "1983-08-04"),
    ("Damien Chazelle", "1985-01-19"),
    ("Joel Coen", "1954-11-29"),
    ("Ethan Coen", "1957-09-21"),
    ("Alfonso Cuarón", "1961-11-28"),
    ("Guillermo del Toro", "1964-10-09"),
    ("Sam Mendes", "1965-08-01"),
    ("Matt Reeves", "1966-04-27"),
    ("Todd Phillips", "1970-12-20"),
    ("Rian Johnson", "1973-12-17"),
    ("George Miller", "1945-03-03"),
    ("Clint Eastwood", "1930-05-31"),
    ("Paul Thomas Anderson", "1970-06-26"),
    ("Taika Waititi", "1975-08-16"),
    ("Alejandro G. Iñárritu", "1963-08-15"),
    ("Darren Aronofsky", "1969-02-12"),
    ("Wes Anderson", "1969-05-01"),
    ("Lana Wachowski", "1965-06-21"),
    ("Lilly Wachowski", "1967-12-29"),
    ("George Lucas", "1944-05-14"),
    ("Irvin Kershner", "1923-04-29"),
    ("J.J. Abrams", "1966-06-27"),
    ("Anthony Russo", "1970-02-03"),
    ("Joe Russo", "1971-07-18"),
    ("Joss Whedon", "1964-06-23"),
    ("Jon Favreau", "1966-10-19"),
    ("James Gunn", "1966-08-05"),
    ("Jon Watts", "1981-06-28"),
    ("Ryan Coogler", "1986-05-23"),
    ("Noah Baumbach", "1969-09-03"),
    ("John Krasinski", "1979-10-20"),
    ("Doug Liman", "1965-07-24"),
    ("James McTeigue", "1967-12-29"),
    ("David Frankel", "1959-04-02"),
    ("Adam McKay", "1968-04-17"),
    ("Martin Campbell", "1943-10-24"),
]

# key -> (FullName, BirthDate, PhotoFilename)
ACTORS = {
    "bale": ("Christian Bale", "1974-01-30", "bale.jpg"),
    "bardem": ("Javier Bardem", "1969-03-01", "bardem.jpg"),
    "blanchett": ("Cate Blanchett", "1969-05-14", "blanchett.jpg"),
    "blunt": ("Emily Blunt", "1983-02-23", "blunt.jpg"),
    "boseman": ("Chadwick Boseman", "1976-11-29", "boseman.jpg"),
    "boyega": ("John Boyega", "1992-03-17", "boyega.jpg"),
    "brando": ("Marlon Brando", "1924-04-03", "brando.jpg"),
    "buscemi": ("Steve Buscemi", "1957-12-13", "buscemi.jpg"),
    "caan": ("James Caan", "1940-03-26", "caan.jpg"),
    "caine": ("Michael Caine", "1933-03-14", "caine.jpg"),
    "carter": ("Helena Bonham Carter", "1966-05-26", "carter.jpg"),
    "chalamet": ("Timothée Chalamet", "1995-12-27", "chalamet.jpg"),
    "chastain": ("Jessica Chastain", "1977-03-24", "chastain.jpg"),
    "cooper": ("Bradley Cooper", "1975-01-05", "cooper.jpg"),
    "craig": ("Daniel Craig", "1968-03-02", "craig.jpg"),
    "crowe": ("Russell Crowe", "1964-04-07", "crowe.jpg"),
    "cruise": ("Tom Cruise", "1962-07-03", "cruise.jpg"),
    "cumberbatch": ("Benedict Cumberbatch", "1976-07-19", "cumberbatch.jpg"),
    "dafoe": ("Willem Dafoe", "1955-07-22", "dafoe.jpg"),
    "damon": ("Matt Damon", "1970-10-08", "damon.jpg"),
    "dano": ("Paul Dano", "1984-06-19", "dano.jpg"),
    "daylewis": ("Daniel Day-Lewis", "1957-04-29", "daylewis.jpg"),
    "deniro": ("Robert De Niro", "1943-08-17", "deniro.jpg"),
    "depp": ("Johnny Depp", "1963-06-09", "depp.jpg"),
    "downeyjr": ("Robert Downey Jr.", "1965-04-04", "downeyjr.jpg"),
    "driver": ("Adam Driver", "1983-11-19", "driver.jpg"),
    "duvall": ("Robert Duvall", "1931-01-05", "duvall.jpg"),
    "evans": ("Chris Evans", "1981-06-13", "evans.jpg"),
    "farrell": ("Colin Farrell", "1976-05-31", "farrell.jpg"),
    "ferguson": ("Rebecca Ferguson", "1983-10-19", "ferguson.jpg"),
    "fiennes": ("Ralph Fiennes", "1962-12-22", "fiennes.jpg"),
    "firth": ("Colin Firth", "1960-09-10", "firth.jpg"),
    "fishburne": ("Laurence Fishburne", "1961-07-30", "fishburne.jpg"),
    "fisher": ("Carrie Fisher", "1956-10-21", "fisher.jpg"),
    "ford": ("Harrison Ford", "1942-07-13", "ford.jpg"),
    "foxx": ("Jamie Foxx", "1967-12-13", "foxx.jpg"),
    "freeman": ("Morgan Freeman", "1937-06-01", "freeman.jpg"),
    "gosling": ("Ryan Gosling", "1980-11-12", "gosling.jpg"),
    "hamill": ("Mark Hamill", "1951-09-25", "hamill.jpg"),
    "hanks": ("Tom Hanks", "1956-07-09", "hanks.jpg"),
    "hardy": ("Tom Hardy", "1977-09-15", "hardy.jpg"),
    "hathaway": ("Anne Hathaway", "1982-11-12", "hathaway.jpg"),
    "hawke": ("Ethan Hawke", "1970-11-06", "hawke.jpg"),
    "hemsworth": ("Chris Hemsworth", "1983-08-11", "hemsworth.jpg"),
    "holland": ("Tom Holland", "1996-06-01", "holland.jpg"),
    "isaac": ("Oscar Isaac", "1979-03-09", "isaac.jpg"),
    "jackman": ("Hugh Jackman", "1968-10-12", "jackman.jpg"),
    "jackson": ("Samuel L. Jackson", "1948-12-21", "jackson.jpg"),
    "johansson": ("Scarlett Johansson", "1984-11-22", "johansson.jpg"),
    "kaluuya": ("Daniel Kaluuya", "1989-02-24", "kaluuya.jpg"),
    "keaton": ("Michael Keaton", "1951-09-05", "keaton.jpg"),
    "keitel": ("Harvey Keitel", "1939-05-13", "keitel.jpg"),
    "kravitz": ("Zoë Kravitz", "1988-12-01", "kravitz.jpg"),
    "larson": ("Brie Larson", "1989-10-01", "larson.jpg"),
    "ledger": ("Heath Ledger", "1979-04-04", "ledger.jpg"),
    "leo": ("Leonardo DiCaprio", "1974-11-11", "leo.jpg"),
    "maguire": ("Tobey Maguire", "1975-06-27", "maguire.jpg"),
    "mcconaughey": ("Matthew McConaughey", "1969-11-04", "mcconaughey.jpg"),
    "mckellen": ("Ian McKellen", "1939-05-25", "mckellen.jpg"),
    "momoa": ("Jason Momoa", "1979-08-01", "momoa.jpg"),
    "mortensen": ("Viggo Mortensen", "1958-10-20", "mortensen.jpg"),
    "moss": ("Carrie-Anne Moss", "1967-08-21", "moss.jpg"),
    "murphy": ("Cillian Murphy", "1976-05-25", "murphy.jpg"),
    "murray": ("Bill Murray", "1950-09-21", "murray.jpg"),
    "norton": ("Edward Norton", "1969-08-18", "norton.jpg"),
    "oldman": ("Gary Oldman", "1958-03-21", "oldman.jpg"),
    "pacino": ("Al Pacino", "1940-04-25", "pacino.jpg"),
    "pattinson": ("Robert Pattinson", "1986-05-13", "pattinson.jpg"),
    "pearce": ("Guy Pearce", "1967-10-05", "pearce.jpg"),
    "pesci": ("Joe Pesci", "1943-02-09", "pesci.jpg"),
    "phoenix": ("Joaquin Phoenix", "1974-10-28", "phoenix.jpg"),
    "pitt": ("Brad Pitt", "1963-12-18", "pitt.jpg"),
    "portman": ("Natalie Portman", "1981-06-09", "portman.jpg"),
    "post": ("Pete Postlethwaite", "1946-02-07", "post.jpg"),
    "pratt": ("Chris Pratt", "1979-06-21", "pratt.jpg"),
    "pugh": ("Florence Pugh", "1996-01-03", "pugh.jpg"),
    "reeves": ("Keanu Reeves", "1964-09-02", "reeves.jpg"),
    "reynolds": ("Ryan Reynolds", "1976-10-23", "reynolds.jpg"),
    "ridley": ("Daisy Ridley", "1992-04-10", "ridley.jpg"),
    "robbie": ("Margot Robbie", "1990-07-02", "robbie.jpg"),
    "ronan": ("Saoirse Ronan", "1994-04-12", "ronan.jpg"),
    "roth": ("Tim Roth", "1961-05-14", "roth.jpg"),
    "rudd": ("Paul Rudd", "1969-04-06", "rudd.jpg"),
    "ruffalo": ("Mark Ruffalo", "1967-11-22", "ruffalo.jpg"),
    "saldana": ("Zoe Saldana", "1978-06-19", "saldana.jpg"),
    "serkis": ("Andy Serkis", "1964-04-20", "serkis.jpg"),
    "shire": ("Talia Shire", "1946-04-25", "shire.jpg"),
    "song": ("Song Kang-ho", "1967-01-17", "song.jpg"),
    "stone": ("Emma Stone", "1988-11-06", "stone.jpg"),
    "streep": ("Meryl Streep", "1949-06-22", "streep.jpg"),
    "taylorjoy": ("Anya Taylor-Joy", "1996-04-16", "taylorjoy.jpg"),
    "theron": ("Charlize Theron", "1975-08-07", "theron.jpg"),
    "thurman": ("Uma Thurman", "1970-04-29", "thurman.jpg"),
    "travolta": ("John Travolta", "1954-02-18", "travolta.jpg"),
    "waltz": ("Christoph Waltz", "1956-10-04", "waltz.jpg"),
    "weaver": ("Sigourney Weaver", "1949-10-08", "weaver.jpg"),
    "weaving": ("Hugo Weaving", "1960-04-04", "weaving.jpg"),
    "willis": ("Bruce Willis", "1955-03-19", "willis.jpg"),
    "winslet": ("Kate Winslet", "1975-10-05", "winslet.jpg"),
    "wood": ("Elijah Wood", "1981-01-28", "wood.jpg"),
    "zendaya": ("Zendaya", "1996-09-01", "zendaya.jpg"),
}

# (title, year, runtime, rating, poster_file, desc, genres, directors, actor_keys)
MOVIES = [
    ("1917", 2019, 119, "R", "1917.jpg", "Two British soldiers race against time across enemy territory in World War I to deliver a message that could save 1,600 men.", ["War", "Drama", "Action"], ["Sam Mendes"], ["cumberbatch", "firth"]),
    ("2001: A Space Odyssey", 1968, 149, "G", "2001.jpg", "A mysterious monolith guides humanity's evolution, leading to a fateful voyage to Jupiter aboard the sentient ship HAL 9000.", ["Sci-Fi", "Mystery", "Adventure"], ["Stanley Kubrick"], ["caine"]),
    ("Alien", 1979, 117, "R", "alien.jpg", "The crew of the commercial space tug Nostromo encounters a deadly extraterrestrial organism aboard an unknown derelict ship.", ["Sci-Fi", "Horror", "Thriller"], ["Ridley Scott"], ["weaver"]),
    ("Arrival", 2016, 116, "PG-13", "arrival.jpg", "A linguist is recruited by the military to decipher the language of mysterious extraterrestrial spacecraft before global war erupts.", ["Sci-Fi", "Drama", "Mystery"], ["Denis Villeneuve"], ["hawke", "rudd"]),
    ("Avatar", 2009, 162, "PG-13", "avatar.jpg", "A paraplegic Marine dispatched to the moon Pandora becomes torn between following orders and protecting the indigenous Na'vi.", ["Sci-Fi", "Action", "Adventure"], ["James Cameron"], ["saldana", "weaver"]),
    ("The Avengers", 2012, 143, "PG-13", "avengers.jpg", "Earth's mightiest heroes must assemble and learn to fight as a team to stop Loki and his alien army from enslaving humanity.", ["Action", "Sci-Fi", "Adventure"], ["Joss Whedon"], ["downeyjr", "evans", "johansson", "ruffalo", "hemsworth", "jackson"]),
    ("Barbie", 2023, 114, "PG-13", "barbie.jpg", "Barbie and Ken leave the perfection of Barbieland behind for a journey of self-discovery into the unpredictable real world.", ["Comedy", "Adventure", "Fantasy"], ["Greta Gerwig"], ["robbie", "gosling", "ferguson"]),
    ("Inglourious Basterds", 2009, 153, "R", "basterds.jpg", "In Nazi-occupied France, a squad of Jewish-American soldiers and a cinema owner separately plot to assassinate Third Reich leaders.", ["War", "Drama", "Thriller"], ["Quentin Tarantino"], ["pitt", "waltz", "jackson"]),
    ("Batman Begins", 2005, 140, "PG-13", "batmanbegins.jpg", "After training with the League of Shadows, Bruce Wayne returns to Gotham City to wage a nocturnal war against corruption and fear.", ["Action", "Crime", "Drama"], ["Christopher Nolan"], ["bale", "caine", "oldman", "freeman", "murphy"]),
    ("The Curious Case of Benjamin Button", 2008, 166, "PG-13", "benjamin.jpg", "Born with the physical appearance of an elderly man, Benjamin Button ages backward through twentieth-century New Orleans.", ["Drama", "Fantasy", "Romance"], ["David Fincher"], ["pitt", "blanchett"]),
    ("Birdman", 2014, 119, "R", "birdman.jpg", "A washed-up superhero actor attempts to revive his career by mounting an ambitious Broadway play while battling his inner ego.", ["Drama", "Comedy"], ["Alejandro G. Iñárritu"], ["keaton", "norton", "stone"]),
    ("Black Panther", 2018, 134, "PG-13", "blackpanther.jpg", "T'Challa returns home to the technologically advanced African nation of Wakanda to take his rightful place as king.", ["Action", "Adventure", "Sci-Fi"], ["Ryan Coogler"], ["boseman", "serkis"]),
    ("Black Swan", 2010, 108, "R", "blackswan.jpg", "A committed ballet dancer slowly loses her grip on reality when competing for the dual lead role in Swan Lake.", ["Drama", "Thriller", "Mystery"], ["Darren Aronofsky"], ["portman"]),
    ("Blade Runner 2049", 2017, 164, "R", "br2049.jpg", "Young blade runner K unearths a long-buried secret that leads him on a quest to find former blade runner Rick Deckard.", ["Sci-Fi", "Mystery", "Film-Noir"], ["Denis Villeneuve"], ["gosling", "ford", "depp"]),
    ("Casino", 1995, 178, "R", "casino.jpg", "A meticulous Mafia handicapper oversees a Las Vegas casino empire as greed, betrayal, and violence close in.", ["Crime", "Drama"], ["Martin Scorsese"], ["deniro", "pesci"]),
    ("Casino Royale", 2006, 144, "PG-13", "casinoroyale.jpg", "Newly minted 007 James Bond enters a high-stakes poker game in Montenegro to bankrupt terrorist financier Le Chiffre.", ["Action", "Thriller", "Adventure"], ["Martin Campbell"], ["craig"]),
    ("Catch Me If You Can", 2002, 141, "PG-13", "catchme.jpg", "A brilliant young con artist successfully poses as a pilot, doctor, and prosecutor while an FBI agent relentlessly pursues him.", ["Biography", "Crime", "Drama"], ["Steven Spielberg"], ["leo", "hanks"]),
    ("Children of Men", 2006, 109, "R", "childrenofmen.jpg", "In a bleak 2027 where humanity faces extinction from infertility, a disillusioned bureaucrat must protect a miraculously pregnant woman.", ["Sci-Fi", "Thriller", "Drama"], ["Alfonso Cuarón"], ["caine"]),
    ("A Clockwork Orange", 1971, 136, "R", "clockwork.jpg", "In a dystopian Britain, charismatic delinquent Alex undergoes an experimental psychological conditioning program.", ["Crime", "Sci-Fi", "Drama"], ["Stanley Kubrick"], ["oldman"]),
    ("The Dark Knight", 2008, 152, "PG-13", "darkknight.jpg", "When the anarchic Joker plunges Gotham into chaos, Batman faces his greatest psychological and moral test.", ["Action", "Crime", "Thriller"], ["Christopher Nolan"], ["bale", "ledger", "caine", "oldman", "freeman", "murphy"]),
    ("The Departed", 2006, 151, "R", "departed.jpg", "An undercover cop and a mole inside the Boston police department race to uncover each other's identity.", ["Crime", "Drama", "Thriller"], ["Martin Scorsese"], ["leo", "damon", "waltz"]),
    ("Django Unchained", 2012, 165, "R", "django.jpg", "With the help of a German bounty hunter, a freed slave sets out to rescue his wife from a brutal Mississippi plantation owner.", ["Western", "Drama"], ["Quentin Tarantino"], ["foxx", "waltz", "leo", "jackson"]),
    ("Don't Look Up", 2021, 138, "R", "dontlookup.jpg", "Two low-level astronomers embark on a frantic media tour to warn an indifferent humanity of an approaching planet-killing comet.", ["Comedy", "Drama", "Sci-Fi"], ["Adam McKay"], ["leo", "streep", "chalamet", "blanchett"]),
    ("Dune", 2021, 155, "PG-13", "dune.jpg", "Paul Atreides must travel to the most dangerous planet in the universe to ensure the future of his family and people.", ["Sci-Fi", "Adventure", "Drama"], ["Denis Villeneuve"], ["chalamet", "ferguson", "isaac", "zendaya", "bardem", "momoa"]),
    ("Dune: Part Two", 2024, 166, "PG-13", "dune2.jpg", "Paul Atreides unites with Chani and the Fremen while seeking revenge against the conspirators who destroyed his family.", ["Sci-Fi", "Adventure", "Action"], ["Denis Villeneuve"], ["chalamet", "zendaya", "ferguson", "bardem", "pugh"]),
    ("Edge of Tomorrow", 2014, 113, "PG-13", "edge.jpg", "A military officer relives the same brutal combat day in a time loop, growing sharper each cycle alongside an elite warrior.", ["Action", "Sci-Fi"], ["Doug Liman"], ["cruise", "blunt"]),
    ("Avengers: Endgame", 2019, 181, "PG-13", "endgame.jpg", "After the devastating snap, the remaining Avengers assemble once more to reverse Thanos's actions and restore order to the universe.", ["Action", "Adventure", "Sci-Fi"], ["Anthony Russo", "Joe Russo"], ["downeyjr", "evans", "johansson", "ruffalo", "hemsworth", "rudd", "larson"]),
    ("Fargo", 1996, 98, "R", "fargo.jpg", "A Minnesota car salesman's staged kidnapping spirals into a trail of dark comedy and blood investigated by a pregnant police chief.", ["Crime", "Thriller", "Film-Noir"], ["Joel Coen", "Ethan Coen"], ["buscemi"]),
    ("Fight Club", 1999, 139, "R", "fightclub.jpg", "An insomniac office worker and a devil-may-care soapmaker form an underground fight club that mutates into something far darker.", ["Drama", "Thriller"], ["David Fincher"], ["pitt", "norton", "carter"]),
    ("Star Wars: The Force Awakens", 2015, 138, "PG-13", "forceawakens.jpg", "Thirty years after the Galactic Empire's fall, a scavenger and a defector join forces with Resistance legends to find Luke Skywalker.", ["Sci-Fi", "Action", "Adventure"], ["J.J. Abrams"], ["ridley", "boyega", "driver", "isaac", "ford", "fisher", "hamill"]),
    ("Mad Max: Fury Road", 2015, 120, "R", "furyroad.jpg", "In a stark desert wasteland, Imperator Furiosa and Max Rockatansky flee a tyrannical warlord across a relentless armored pursuit.", ["Action", "Adventure", "Sci-Fi"], ["George Miller"], ["hardy", "theron"]),
    ("Get Out", 2017, 104, "R", "getout.jpg", "A young Black photographer visits his girlfriend's family estate for the weekend, uncovering a terrifying secret beneath polite facades.", ["Horror", "Mystery", "Thriller"], ["Jordan Peele"], ["kaluuya"]),
    ("Gladiator", 2000, 155, "R", "gladiator.jpg", "A betrayed Roman general rises from slavery through the bloody arenas of the Colosseum to avenge his murdered family.", ["Action", "Adventure", "Drama"], ["Ridley Scott"], ["crowe", "phoenix"]),
    ("Glass Onion: A Knives Out Mystery", 2022, 139, "PG-13", "glassonion.jpg", "Detective Benoit Blanc travels to a tech billionaire's private Greek island where a murder-mystery party turns deadly.", ["Mystery", "Crime", "Comedy"], ["Rian Johnson"], ["craig", "norton"]),
    ("The Godfather", 1972, 175, "R", "godfather.jpg", "The aging patriarch of an organized crime dynasty transfers control of his clandestine empire to his reluctant youngest son.", ["Crime", "Drama"], ["Francis Ford Coppola"], ["brando", "pacino", "caan", "duvall", "shire"]),
    ("The Godfather Part II", 1974, 202, "R", "godfather2.jpg", "The early life of Vito Corleone in 1920s New York unfolds alongside his son Michael's tightening grip on the family syndicate.", ["Crime", "Drama"], ["Francis Ford Coppola"], ["pacino", "deniro", "duvall", "shire"]),
    ("Goodfellas", 1990, 145, "R", "goodfellas.jpg", "The rise and fall of mob associate Henry Hill across three decades of New York organized crime.", ["Biography", "Crime", "Drama"], ["Martin Scorsese"], ["deniro", "pesci", "jackson"]),
    ("Guardians of the Galaxy", 2014, 121, "PG-13", "gotg.jpg", "An unlikely band of intergalactic misfits teams up to keep a coveted cosmic orb out of a fanatical warlord's hands.", ["Action", "Adventure", "Comedy"], ["James Gunn"], ["pratt", "saldana", "cooper"]),
    ("The Grand Budapest Hotel", 2014, 99, "R", "grandbudapest.jpg", "A legendary concierge at a famous European hotel teams with his lobby boy to prove his innocence in a priceless painting theft.", ["Comedy", "Adventure", "Drama"], ["Wes Anderson"], ["fiennes", "ronan", "dafoe", "murray", "norton"]),
    ("Gran Torino", 2008, 116, "R", "grantorino.jpg", "A cantankerous Korean War veteran confronts his own prejudices while protecting his Hmong neighbors from local gang violence.", ["Drama"], ["Clint Eastwood"], ["crowe"]),
    ("Gravity", 2013, 91, "PG-13", "gravity.jpg", "Two astronauts fight for survival in deep orbit after catastrophic debris destroys their space shuttle.", ["Sci-Fi", "Thriller", "Drama"], ["Alfonso Cuarón"], ["crowe"]),
    ("The Hateful Eight", 2015, 168, "R", "hateful.jpg", "In post-Civil War Wyoming, eight strangers trapped in a blizzard-bound stagecoach stopover realize not all of them are who they claim.", ["Western", "Mystery", "Crime"], ["Quentin Tarantino"], ["jackson", "roth", "waltz"]),
    ("Once Upon a Time in Hollywood", 2019, 161, "R", "hollywood.jpg", "A fading television actor and his longtime stunt double navigate a rapidly changing 1969 Los Angeles film industry.", ["Comedy", "Drama"], ["Quentin Tarantino"], ["leo", "pitt", "robbie", "pacino"]),
    ("Inception", 2010, 148, "PG-13", "inception.jpg", "A skilled thief who steals corporate secrets through dream-sharing technology is offered a chance to plant an idea into a target's subconscious.", ["Sci-Fi", "Action", "Thriller"], ["Christopher Nolan"], ["leo", "hardy", "murphy", "caine", "post"]),
    ("Avengers: Infinity War", 2018, 149, "PG-13", "infinitywar.jpg", "The Avengers and their allies risk everything to defeat the cosmic titan Thanos before he collects all six Infinity Stones.", ["Action", "Adventure", "Sci-Fi"], ["Anthony Russo", "Joe Russo"], ["downeyjr", "evans", "hemsworth", "ruffalo", "johansson", "cumberbatch", "boseman", "holland", "pratt"]),
    ("Interstellar", 2014, 169, "PG-13", "interstellar.jpg", "When Earth becomes uninhabitable, a team of explorers travels through a wormhole near Saturn to secure humanity's survival.", ["Sci-Fi", "Drama", "Adventure"], ["Christopher Nolan"], ["mcconaughey", "hathaway", "chastain", "caine", "damon"]),
    ("Iron Man", 2008, 126, "PG-13", "ironman.jpg", "After surviving captivity in a cave, billionaire inventor Tony Stark builds a high-tech armored suit to fight global threats.", ["Action", "Sci-Fi", "Adventure"], ["Jon Favreau"], ["downeyjr", "jackson"]),
    ("Jojo Rabbit", 2019, 108, "PG-13", "jojorabbit.jpg", "A lonely German boy in the final days of World War II discovers his mother is hiding a Jewish girl in their attic.", ["Comedy", "Drama", "War"], ["Taika Waititi"], ["johansson"]),
    ("Joker", 2019, 122, "R", "joker.jpg", "Failed comedian Arthur Fleck descends into madness and sparks a violent counterculture uprising in a decaying Gotham City.", ["Crime", "Drama", "Thriller"], ["Todd Phillips"], ["phoenix", "deniro"]),
    ("Jurassic Park", 1993, 127, "PG-13", "jurassic.jpg", "A billionaire's dinosaur theme park suffers a catastrophic security failure during a preview tour for visiting scientists.", ["Adventure", "Sci-Fi", "Thriller"], ["Steven Spielberg"], ["jackson"]),
    ("Kill Bill: Vol. 1", 2003, 111, "R", "killbill1.jpg", "Awakening from a four-year coma, a former assassin embarks on a bloody quest for vengeance against the squad that betrayed her.", ["Action", "Crime", "Thriller"], ["Quentin Tarantino"], ["thurman"]),
    ("Kill Bill: Vol. 2", 2004, 137, "R", "killbill2.jpg", "The Bride continues her relentless campaign of revenge, culminating in a final confrontation with her former mentor, Bill.", ["Action", "Crime", "Thriller"], ["Quentin Tarantino"], ["thurman"]),
    ("Knives Out", 2019, 130, "PG-13", "knivesout.jpg", "An eccentric private detective investigates the suspicious death of a wealthy crime novelist amid his greedy, fractured family.", ["Mystery", "Comedy", "Crime"], ["Rian Johnson"], ["craig", "evans"]),
    ("La La Land", 2016, 128, "PG-13", "lalaland.jpg", "An aspiring actress and a dedicated jazz pianist fall in love in Los Angeles while struggling to reconcile their artistic ambitions.", ["Romance", "Drama"], ["Damien Chazelle"], ["gosling", "stone"]),
    ("The Big Lebowski", 1998, 117, "R", "lebowski.jpg", "Los Angeles slacker Jeff 'The Dude' Lebowski is drawn into a bizarre kidnapping scheme after being mistaken for a millionaire.", ["Comedy", "Crime"], ["Joel Coen", "Ethan Coen"], ["buscemi"]),
    ("Little Women", 2019, 135, "PG", "littlewomen.jpg", "The four March sisters come of age in post-Civil War Massachusetts, balancing artistic independence, love, and family ties.", ["Drama", "Romance"], ["Greta Gerwig"], ["ronan", "pugh", "chalamet", "streep"]),
    ("The Lord of the Rings: The Fellowship of the Ring", 2001, 178, "PG-13", "lotr1.jpg", "A meek Hobbit inherits the One Ring and joins a fellowship of heroes to destroy it in the fires of Mount Doom.", ["Fantasy", "Adventure", "Action"], ["Peter Jackson"], ["wood", "mckellen", "mortensen", "serkis", "blanchett"]),
    ("The Lord of the Rings: The Two Towers", 2002, 179, "PG-13", "lotr2.jpg", "While Frodo and Sam press toward Mordor with Gollum, the fractured fellowship rallies Middle-earth against Saruman's armies.", ["Fantasy", "Adventure", "Action"], ["Peter Jackson"], ["wood", "mckellen", "mortensen", "serkis", "blanchett"]),
    ("The Lord of the Rings: The Return of the King", 2003, 201, "PG-13", "lotr3.jpg", "Aragorn claims his royal destiny to defend Minas Tirith as Frodo reaches the slopes of Mount Doom.", ["Fantasy", "Adventure", "Action"], ["Peter Jackson"], ["wood", "mckellen", "mortensen", "serkis", "blanchett"]),
    ("Marriage Story", 2019, 137, "R", "marriage.jpg", "A stage director and his actress wife endure an emotionally grueling coast-to-coast divorce that tests their remaining care.", ["Drama", "Romance"], ["Noah Baumbach"], ["driver", "johansson"]),
    ("The Martian", 2015, 144, "PG-13", "martian.jpg", "Presumed dead and left behind on Mars, botanist Mark Watney uses ingenuity and science to survive until NASA can mount a rescue.", ["Sci-Fi", "Adventure", "Drama"], ["Ridley Scott"], ["damon", "chastain"]),
    ("The Matrix", 1999, 136, "R", "matrix.jpg", "Computer hacker Neo discovers that reality is a simulated prison created by sentient machines and joins the human rebellion.", ["Sci-Fi", "Action"], ["Lana Wachowski", "Lilly Wachowski"], ["reeves", "fishburne", "moss", "weaving"]),
    ("The Matrix Reloaded", 2003, 138, "R", "matrix2.jpg", "Neo and the rebel leaders have 72 hours to unlock the Source before the machine army breaches the last human city of Zion.", ["Sci-Fi", "Action"], ["Lana Wachowski", "Lilly Wachowski"], ["reeves", "fishburne", "moss", "weaving"]),
    ("Million Dollar Baby", 2004, 132, "PG-13", "milliondollar.jpg", "A hardened boxing trainer reluctantly mentors an underdog waitress determined to become a champion.", ["Drama"], ["Clint Eastwood"], ["freeman"]),
    ("No Country for Old Men", 2007, 122, "R", "nocountry.jpg", "A Texas hunter stumbles upon two million dollars from a botched drug deal, drawing the pursuit of an unstoppable hitman.", ["Crime", "Thriller", "Film-Noir"], ["Joel Coen", "Ethan Coen"], ["bardem"]),
    ("Nope", 2022, 130, "R", "nope.jpg", "Siblings running a California horse ranch attempt to capture video proof of an ominous territorial presence in the sky.", ["Horror", "Mystery", "Sci-Fi"], ["Jordan Peele"], ["kaluuya"]),
    ("Spider-Man: No Way Home", 2021, 148, "PG-13", "nowayhome.jpg", "With Spider-Man's identity exposed, a fractured spell rips open the multiverse, bringing villains and allies from across realities.", ["Action", "Adventure", "Sci-Fi"], ["Jon Watts"], ["holland", "zendaya", "cumberbatch", "dafoe", "maguire"]),
    ("Oppenheimer", 2023, 180, "R", "oppenheimer.jpg", "Theoretical physicist J. Robert Oppenheimer leads the Manhattan Project to build the atomic bomb, reshaping history and his conscience.", ["Biography", "Drama", "History"], ["Christopher Nolan"], ["murphy", "blunt", "damon", "downeyjr", "pugh", "oldman"]),
    ("Parasite", 2019, 132, "R", "parasite.jpg", "Greed and class discrimination threaten a symbiotic relationship between a struggling Seoul family and a wealthy household.", ["Thriller", "Drama", "Comedy"], ["Bong Joon-ho"], ["song"]),
    ("The Devil Wears Prada", 2006, 109, "PG-13", "prada.jpg", "A recent journalism graduate lands a coveted assistant job under Runway magazine's ruthless, demanding editor-in-chief.", ["Comedy", "Drama"], ["David Frankel"], ["streep", "hathaway", "blunt"]),
    ("The Prestige", 2006, 130, "PG-13", "prestige.jpg", "In Victorian London, two rival stage magicians engage in an escalating obsession to craft the ultimate illusion.", ["Mystery", "Drama", "Sci-Fi"], ["Christopher Nolan"], ["bale", "jackman", "johansson", "caine"]),
    ("Prometheus", 2012, 124, "R", "prometheus.jpg", "Clues to humanity's origin lead a scientific expedition to a distant moon, where they awaken a terrifying threat.", ["Sci-Fi", "Mystery", "Horror"], ["Ridley Scott"], ["theron"]),
    ("Pulp Fiction", 1994, 154, "R", "pulp.jpg", "The lives of two mob hitmen, a boxer, and a pair of diner bandits intertwine in four tales of crime and redemption.", ["Crime", "Drama"], ["Quentin Tarantino"], ["travolta", "jackson", "thurman", "willis", "keitel", "roth", "buscemi"]),
    ("A Quiet Place", 2018, 90, "PG-13", "quietplace.jpg", "In a post-apocalyptic world overrun by blind sound-hunting creatures, a family must live in near-total silence to survive.", ["Horror", "Sci-Fi", "Thriller"], ["John Krasinski"], ["blunt"]),
    ("Thor: Ragnarok", 2017, 130, "PG-13", "ragnarok.jpg", "Imprisoned on the distant planet Sakaar without his hammer, Thor must win a gladiatorial duel to save Asgard from Hela.", ["Action", "Adventure", "Comedy"], ["Taika Waititi"], ["hemsworth", "blanchett", "ruffalo", "cumberbatch"]),
    ("Reservoir Dogs", 1992, 99, "R", "reservoirdogs.jpg", "After a jewelry heist goes catastrophically wrong, surviving criminals suspect one among them is an undercover police informant.", ["Crime", "Thriller", "Film-Noir"], ["Quentin Tarantino"], ["keitel", "roth", "buscemi"]),
    ("The Revenant", 2015, 156, "R", "revenant.jpg", "Mauled by a bear and left for dead in the 1823 wilderness, frontiersman Hugh Glass fights across frozen terrain for vengeance.", ["Adventure", "Drama", "Western"], ["Alejandro G. Iñárritu"], ["leo", "hardy"]),
    ("Roma", 2018, 135, "R", "roma.jpg", "An intimate portrait of a year in the life of a middle-class family's domestic worker in 1970s Mexico City.", ["Drama", "History"], ["Alfonso Cuarón"], ["murphy"]),
    ("Saving Private Ryan", 1998, 169, "R", "ryan.jpg", "Following the Normandy landings, a squad of U.S. soldiers ventures behind enemy lines to retrieve a paratrooper whose brothers died in action.", ["War", "Drama", "History"], ["Steven Spielberg"], ["hanks", "damon"]),
    ("Se7en", 1995, 127, "R", "seven.jpg", "Two homicide detectives hunt a methodical serial killer who uses the seven deadly sins as the motif for his crimes.", ["Crime", "Mystery", "Film-Noir"], ["David Fincher"], ["pitt", "freeman"]),
    ("The Shape of Water", 2017, 123, "R", "shapeofwater.jpg", "At a 1962 high-security government laboratory, a mute janitor forms a profound bond with an amphibious creature held in captivity.", ["Fantasy", "Drama", "Romance"], ["Guillermo del Toro"], ["hawke"]),
    ("The Shining", 1980, 146, "R", "shining.jpg", "An isolated winter caretaker job at the Overlook Hotel pushes a struggling writer into murderous psychosis.", ["Horror", "Mystery"], ["Stanley Kubrick"], ["deniro"]),
    ("Shutter Island", 2010, 138, "R", "shutter.jpg", "In 1954, a U.S. Marshal investigates a patient's disappearance from a psychiatric facility on a storm-battered island.", ["Mystery", "Thriller", "Film-Noir"], ["Martin Scorsese"], ["leo", "ruffalo"]),
    ("Sicario", 2015, 121, "R", "sicario.jpg", "An idealistic FBI agent is enlisted by a covert government task force to aid in the escalating war against drugs on the U.S.-Mexico border.", ["Action", "Crime", "Thriller"], ["Denis Villeneuve"], ["blunt"]),
    ("Skyfall", 2012, 143, "PG-13", "skyfall.jpg", "James Bond's loyalty to M is tested when her past returns to haunt MI6 in the form of cyberterrorist Raoul Silva.", ["Action", "Thriller", "Adventure"], ["Sam Mendes"], ["craig", "bardem", "fiennes"]),
    ("Snowpiercer", 2013, 126, "R", "snowpiercer.jpg", "In a frozen future, the last survivors of humanity inhabit a perpetually moving train divided by rigid class warfare.", ["Sci-Fi", "Action", "Drama"], ["Bong Joon-ho"], ["evans", "song"]),
    ("Star Wars: Episode IV - A New Hope", 1977, 121, "PG", "starwars4.jpg", "Farmboy Luke Skywalker joins forces with a Jedi Knight, a cocky pilot, and two droids to rescue Princess Leia and destroy the Death Star.", ["Sci-Fi", "Adventure", "Action"], ["George Lucas"], ["hamill", "ford", "fisher"]),
    ("Star Wars: Episode V - The Empire Strikes Back", 1980, 124, "PG", "starwars5.jpg", "As the Empire relentlessly hunts the Rebels across the galaxy, Luke trains with Yoda while Darth Vader sets a trap on Bespin.", ["Sci-Fi", "Adventure", "Action"], ["Irvin Kershner"], ["hamill", "ford", "fisher"]),
    ("Terminator 2: Judgment Day", 1991, 137, "R", "t2.jpg", "A reprogrammed cyborg is sent back in time to protect young John Connor from a nearly indestructible liquid-metal assassin.", ["Sci-Fi", "Action", "Thriller"], ["James Cameron"], ["weaver"]),
    ("The Dark Knight Rises", 2012, 164, "PG-13", "tdkr.jpg", "Eight years after the Joker's reign, Batman resurfaces from exile to defend Gotham from the ruthless mercenary Bane.", ["Action", "Crime", "Thriller"], ["Christopher Nolan"], ["bale", "hardy", "hathaway", "caine", "oldman", "freeman", "murphy"]),
    ("The Batman", 2022, 176, "PG-13", "thebatman.jpg", "In his second year of fighting crime, Batman uncovers deep civic corruption in Gotham while pursuing the cryptic Riddler.", ["Crime", "Mystery", "Film-Noir"], ["Matt Reeves"], ["pattinson", "kravitz", "dano", "farrell", "serkis"]),
    ("Titanic", 1997, 194, "PG-13", "titanic.jpg", "A seventeen-year-old aristocrat falls in love with a kind but penniless artist aboard the ill-fated maiden voyage of the RMS Titanic.", ["Drama", "Romance"], ["James Cameron"], ["leo", "winslet"]),
    ("There Will Be Blood", 2007, 158, "R", "twbb.jpg", "A ruthless silver miner turned oilman builds a California drilling empire consumed by ambition, greed, and isolation.", ["Drama", "History"], ["Paul Thomas Anderson"], ["daylewis", "dano"]),
    ("Unforgiven", 1992, 130, "R", "unforgiven.jpg", "Retired Old West gunslinger William Munny reluctantly takes one last bounty job with his old partner to support his children.", ["Western", "Drama"], ["Clint Eastwood"], ["freeman"]),
    ("Us", 2019, 116, "R", "us.jpg", "A family's serene beach vacation turns into a nightmare when four masked doppelgängers descend upon their home.", ["Horror", "Mystery", "Thriller"], ["Jordan Peele"], ["taylorjoy"]),
    ("V for Vendetta", 2005, 132, "R", "vendetta.jpg", "In a totalitarian future Britain, a masked freedom fighter known as V ignites a revolution with the help of a young woman.", ["Action", "Drama", "Thriller"], ["James McTeigue"], ["portman", "weaving"]),
    ("The Wolf of Wall Street", 2013, 180, "R", "wolf.jpg", "Based on the true story of Jordan Belfort, charting his meteoric rise as a corrupt stockbroker and his inevitable federal downfall.", ["Biography", "Crime", "Comedy"], ["Martin Scorsese"], ["leo", "robbie", "mcconaughey"]),
]


def seed_database(conn) -> None:
    """Populate initial catalog, cast, directors, genres, users, reviews, and watchlist if DB is empty."""
    counts = conn.execute(
        "SELECT "
        "(SELECT COUNT(*) FROM movies), "
        "(SELECT COUNT(*) FROM genres), "
        "(SELECT COUNT(*) FROM directors), "
        "(SELECT COUNT(*) FROM actors), "
        "(SELECT COUNT(*) FROM users)"
    ).fetchone()
    movie_cnt, genre_cnt, director_cnt, actor_cnt, user_cnt = (int(counts[i]) for i in range(5))
    if movie_cnt > 0 or (genre_cnt > 0 and director_cnt > 0 and actor_cnt > 0 and user_cnt > 0):
        return

    try:
        # 1. Genres (preserve any pre-existing rows on partially populated DBs)
        genre_ids: dict[str, int] = {}
        if genre_cnt > 0:
            for row in conn.execute("SELECT GenreID, GenreName FROM genres").fetchall():
                genre_ids[row["GenreName"]] = int(row["GenreID"])
        missing_genres = [(g_name,) for g_name in GENRES if g_name not in genre_ids]
        if missing_genres:
            conn.executemany("INSERT INTO genres (GenreName) VALUES (?)", missing_genres)
            for row in conn.execute("SELECT GenreID, GenreName FROM genres").fetchall():
                genre_ids[row["GenreName"]] = int(row["GenreID"])

        # 2. Directors
        director_ids: dict[str, int] = {}
        if director_cnt > 0:
            for row in conn.execute("SELECT DirectorID, FullName FROM directors").fetchall():
                director_ids[row["FullName"]] = int(row["DirectorID"])
        missing_directors = [
            (d_name, d_dob) for d_name, d_dob in DIRECTORS if d_name not in director_ids
        ]
        if missing_directors:
            conn.executemany(
                "INSERT INTO directors (FullName, BirthDate) VALUES (?, ?)",
                missing_directors,
            )
            for row in conn.execute("SELECT DirectorID, FullName FROM directors").fetchall():
                director_ids[row["FullName"]] = int(row["DirectorID"])

        # 3. Actors (mapped via unique PhotoURL rather than assuming consecutive IDs)
        actor_key_by_photo = {
            f"/assets/actors/{photo_file}": key
            for key, (_, _, photo_file) in ACTORS.items()
        }
        actor_ids: dict[str, int] = {}
        if actor_cnt > 0:
            for row in conn.execute("SELECT ActorID, PhotoURL FROM actors").fetchall():
                key = actor_key_by_photo.get(row["PhotoURL"])
                if key is not None:
                    actor_ids[key] = int(row["ActorID"])
        missing_actors = [
            (a_name, a_dob, f"/assets/actors/{photo_file}")
            for key, (a_name, a_dob, photo_file) in ACTORS.items()
            if key not in actor_ids
        ]
        if missing_actors:
            conn.executemany(
                "INSERT INTO actors (FullName, BirthDate, PhotoURL) VALUES (?, ?, ?)",
                missing_actors,
            )
            for row in conn.execute("SELECT ActorID, PhotoURL FROM actors").fetchall():
                key = actor_key_by_photo.get(row["PhotoURL"])
                if key is not None:
                    actor_ids[key] = int(row["ActorID"])

        # 4. Movies + Batched Junction Links (mapped via unique PosterURL)
        poster_by_url = {f"/assets/posters/{m[4]}": m[4] for m in MOVIES}
        movie_rows = [
            (title, year, runtime, desc, f"/assets/posters/{poster_file}", content_rating)
            for title, year, runtime, content_rating, poster_file, desc, _, _, _ in MOVIES
        ]
        conn.executemany(
            """
            INSERT INTO movies (Title, ReleaseYear, Runtime, Description, PosterURL, ContentRating)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            movie_rows,
        )
        movie_ids: dict[str, int] = {}
        for row in conn.execute("SELECT MovieID, PosterURL FROM movies").fetchall():
            poster_file = poster_by_url.get(row["PosterURL"])
            if poster_file is not None:
                movie_ids[poster_file] = int(row["MovieID"])

        movie_genre_rows: list[tuple[int, int]] = []
        movie_director_rows: list[tuple[int, int]] = []
        movie_cast_rows: list[tuple[int, int]] = []
        for _, _, _, _, poster_file, _, g_list, d_list, a_keys in MOVIES:
            m_id = movie_ids[poster_file]
            for g_name in g_list:
                movie_genre_rows.append((m_id, genre_ids[g_name]))
            for d_name in d_list:
                movie_director_rows.append((m_id, director_ids[d_name]))
            for a_key in a_keys:
                movie_cast_rows.append((m_id, actor_ids[a_key]))

        conn.insert_ignore_many("movie_genres", ("MovieID", "GenreID"), movie_genre_rows)
        conn.insert_ignore_many("movie_directors", ("MovieID", "DirectorID"), movie_director_rows)
        conn.insert_ignore_many("movie_cast", ("MovieID", "ActorID"), movie_cast_rows)

        # 5. Demo Users (only hash passwords for accounts that need insertion)
        demo_users = [
            ("noir_critic", "cinema123", "2026-10-01"),
            ("cinephile", "noir2026", "2026-11-12"),
        ]
        user_ids: dict[str, int] = {}
        if user_cnt > 0:
            for row in conn.execute("SELECT UserID, Username FROM users").fetchall():
                user_ids[row["Username"].lower()] = int(row["UserID"])
        missing_users = [
            (uname, hash_password(raw_pw), jdate)
            for uname, raw_pw, jdate in demo_users
            if uname.lower() not in user_ids
        ]
        if missing_users:
            conn.executemany(
                "INSERT INTO users (Username, Password, JoinDate) VALUES (?, ?, ?)",
                missing_users,
            )
            placeholders = ", ".join("?" for _ in demo_users)
            for row in conn.execute(
                f"SELECT UserID, Username FROM users WHERE Username IN ({placeholders})",
                [u[0] for u in demo_users],
            ).fetchall():
                user_ids[row["Username"].lower()] = int(row["UserID"])

        # 6. Initial Reviews across flagship films
        sample_reviews = [
            ("noir_critic", "darkknight.jpg", 9.6, "Relentless pacing, unforgettable moral tension, and Heath Ledger's towering performance.", "2026-11-20"),
            ("cinephile", "darkknight.jpg", 9.4, "Sets the benchmark for modern crime-thriller cinema with IMAX scale.", "2026-11-25"),
            ("noir_critic", "br2049.jpg", 9.3, "Hypnotic neo-noir cinematography and a haunting meditation on memory and humanity.", "2026-11-21"),
            ("cinephile", "inception.jpg", 9.1, "A razor-sharp heist thriller folded into nested dream architecture.", "2026-11-22"),
            ("noir_critic", "parasite.jpg", 9.5, "Masterful tonal control—razor-edged satire that twists into visceral tragedy.", "2026-11-23"),
            ("cinephile", "godfather.jpg", 9.7, "Operatic, deliberate, and timeless storytelling about power and family.", "2026-11-24"),
            ("noir_critic", "oppenheimer.jpg", 9.2, "An electrifying character study edited like a ticking countdown.", "2026-11-26"),
            ("cinephile", "dune2.jpg", 9.0, "Monumental desert world-building with thunderous sound design.", "2026-11-27"),
            ("noir_critic", "seven.jpg", 9.1, "Rain-soaked dread and an unforgettable final act.", "2026-11-28"),
            ("cinephile", "thebatman.jpg", 8.8, "Gritty detective noir that lets Gotham breathe in shadow and rain.", "2026-11-29"),
            ("noir_critic", "interstellar.jpg", 9.0, "Soaring emotion anchored by Hans Zimmer's organ score and cosmic scale.", "2026-11-30"),
            ("cinephile", "pulp.jpg", 9.2, "Electric dialogue and nonlinear structure that still feels effortlessly cool.", "2026-12-01"),
            ("noir_critic", "nocountry.jpg", 9.1, "Chilling minimalism where silence speaks louder than gunfire.", "2026-12-02"),
            ("cinephile", "shutter.jpg", 8.7, "Claustrophobic atmosphere with a devastating final twist.", "2026-12-03"),
            ("noir_critic", "fightclub.jpg", 8.9, "Piercing late-90s satire with razor-sharp editing.", "2026-12-03"),
        ]
        review_rows = [
            (user_ids[uname.lower()], movie_ids[poster], rating, text, rdate)
            for uname, poster, rating, text, rdate in sample_reviews
        ]
        conn.insert_ignore_many(
            "reviews",
            ("UserID", "MovieID", "Rating", "ReviewText", "ReviewDate"),
            review_rows,
        )

        # 7. Initial Watchlist for demo user
        watchlist_rows = [
            (user_ids["noir_critic"], movie_ids[poster])
            for poster in ["br2049.jpg", "seven.jpg", "parasite.jpg", "dune2.jpg"]
        ]
        conn.insert_ignore_many("watchlist", ("UserID", "MovieID"), watchlist_rows)

        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
