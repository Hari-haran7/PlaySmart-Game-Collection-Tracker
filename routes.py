from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_user, logout_user, current_user, login_required
from app import app, db
from models import User, Game, UserGame
from forms import RegistrationForm, LoginForm, GameForm, SearchForm
import logging

# Home Page
@app.route('/')
def index():
    return render_template('index.html', title='Game Tracker - Home')

# User Registration
@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Your account has been created! You can now log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html', title='Register', form=form)

# User Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            next_page = request.args.get('next')
            flash('Login successful!', 'success')
            return redirect(next_page) if next_page else redirect(url_for('index'))
        else:
            flash('Login unsuccessful. Please check email and password.', 'danger')
    
    return render_template('login.html', title='Login', form=form)

# User Logout
@app.route('/logout')
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# User Profile
@app.route('/profile')
@login_required
def profile():
    user_games = UserGame.query.filter_by(user_id=current_user.id).all()
    total_games = len(user_games)
    played_games = sum(1 for game in user_games if game.played)
    completed_games = sum(1 for game in user_games if game.completed)
    
    return render_template('profile.html', 
                           title='My Profile',
                           total_games=total_games,
                           played_games=played_games,
                           completed_games=completed_games)

# Games List
@app.route('/games')
def games():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 16, type=int)  # Show more games per page
    
    # Sort options
    sort_by = request.args.get('sort', 'name')
    sort_options = {
        'name': Game.name.asc(),
        'name_desc': Game.name.desc(),
        'newest': Game.created_at.desc()
    }
    sort_query = sort_options.get(sort_by, Game.name.asc())
    
    # Get games with pagination
    games = Game.query.order_by(sort_query).paginate(page=page, per_page=per_page)
    
    # Get user's collection games
    user_games_ids = []
    if current_user.is_authenticated:
        user_games = UserGame.query.filter_by(user_id=current_user.id).all()
        user_games_ids = [user_game.game_id for user_game in user_games]
    
    return render_template('games.html', 
                           title='Games Library',
                           games=games,
                           user_games_ids=user_games_ids,
                           current_sort=sort_by)

# Add New Game (Admin only functionality in a real app)
@app.route('/add_game', methods=['GET', 'POST'])
@login_required
def add_game():
    form = GameForm()
    if form.validate_on_submit():
        game = Game(name=form.name.data,
                    description=form.description.data,
                    image_url=form.image_url.data)
        db.session.add(game)
        db.session.commit()
        flash('Game added successfully!', 'success')
        return redirect(url_for('games'))
    
    return render_template('add_game.html', title='Add Game', form=form)

# User's Game Collection
@app.route('/collection')
@login_required
def collection():
    user_games = (UserGame.query
                  .filter_by(user_id=current_user.id)
                  .join(Game, UserGame.game_id == Game.id)
                  .add_columns(Game.id, Game.name, Game.image_url, 
                              UserGame.played, UserGame.completed, UserGame.notes)
                  .all())
    
    # Format the data for the template
    formatted_games = []
    for game in user_games:
        formatted_games.append({
            'id': game.id,
            'name': game.name,
            'image_url': game.image_url,
            'played': game.played,
            'completed': game.completed,
            'notes': game.notes
        })
    
    return render_template('collection.html', 
                           title='My Collection',
                           user_games=formatted_games)

# Add Game to Collection
@app.route('/add_to_collection/<int:game_id>', methods=['POST'])
@login_required
def add_to_collection(game_id):
    # Check if game exists
    game = Game.query.get_or_404(game_id)
    
    # Check if already in collection
    existing = UserGame.query.filter_by(user_id=current_user.id, game_id=game_id).first()
    if existing:
        flash('Game already in your collection!', 'warning')
        return redirect(url_for('games'))
    
    # Add to collection
    user_game = UserGame(user_id=current_user.id, game_id=game_id)
    db.session.add(user_game)
    db.session.commit()
    
    flash(f'"{game.name}" added to your collection!', 'success')
    
    # Check if this is an AJAX request
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': True})
    return redirect(url_for('games'))

# Remove Game from Collection
@app.route('/remove_from_collection/<int:game_id>', methods=['POST'])
@login_required
def remove_from_collection(game_id):
    user_game = UserGame.query.filter_by(user_id=current_user.id, game_id=game_id).first_or_404()
    game_name = user_game.game.name
    
    db.session.delete(user_game)
    db.session.commit()
    
    flash(f'"{game_name}" removed from your collection!', 'info')
    
    # Check if this is an AJAX request
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': True})
    return redirect(url_for('collection'))

# Update Game Status
@app.route('/update_game_status/<int:game_id>', methods=['POST'])
@login_required
def update_game_status(game_id):
    user_game = UserGame.query.filter_by(user_id=current_user.id, game_id=game_id).first_or_404()
    
    if 'played' in request.form:
        user_game.played = request.form['played'] == 'true'
    
    if 'completed' in request.form:
        user_game.completed = request.form['completed'] == 'true'
    
    if 'notes' in request.form:
        user_game.notes = request.form['notes']
    
    db.session.commit()
    
    # Check if this is an AJAX request
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': True})
    return redirect(url_for('collection'))

# Search Games
@app.route('/search', methods=['GET', 'POST'])
def search():
    form = SearchForm()
    results = []
    
    if request.method == 'POST' and form.validate_on_submit():
        search_term = f"%{form.query.data}%"
        results = Game.query.filter(Game.name.ilike(search_term)).all()
    
    user_games_ids = []
    if current_user.is_authenticated:
        user_games = UserGame.query.filter_by(user_id=current_user.id).all()
        user_games_ids = [user_game.game_id for user_game in user_games]
    
    return render_template('search.html', 
                          title='Search Games', 
                          form=form,
                          results=results,
                          user_games_ids=user_games_ids)

# Sample data initialization (in a real app, this would be done elsewhere)
@app.route('/init_sample_data')
def init_sample_data():
    # Check if there are already games in the database
    if Game.query.count() > 0:
        flash('Sample data already exists!', 'info')
        return redirect(url_for('index'))
    
    # Add sample games with appropriate images
    sample_games = [
        {
            'name': 'The Legend of Zelda: Breath of the Wild',
            'description': 'An open-world adventure game set in a vast, gorgeous world. Players explore the kingdom of Hyrule while battling enemies and solving puzzles.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/c/c6/The_Legend_of_Zelda_Breath_of_the_Wild.jpg'
        },
        {
            'name': 'Red Dead Redemption 2',
            'description': 'An epic tale of life in America\'s unforgiving heartland. A prequel to the original game, it follows outlaw Arthur Morgan in 1899.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/4/44/Red_Dead_Redemption_II.jpg'
        },
        {
            'name': 'The Witcher 3: Wild Hunt',
            'description': 'A fantasy role-playing game following Geralt of Rivia, a monster hunter. Players battle deadly creatures while making choices that affect the game world.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/0/0c/Witcher_3_cover_art.jpg'
        },
        {
            'name': 'God of War (2018)',
            'description': 'An action-adventure game featuring Kratos, the former Greek God of War, now living in the Norse realm with his son Atreus.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/a/a7/God_of_War_4_cover.jpg'
        },
        {
            'name': 'Minecraft',
            'description': 'A sandbox building game allowing players to build with a variety of different blocks in a 3D procedurally generated world.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/5/51/Minecraft_cover.png'
        },
        {
            'name': 'Cyberpunk 2077',
            'description': 'An open-world, action-adventure RPG set in a dystopian future where cybernetic implants are commonplace.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/9/9f/Cyberpunk_2077_box_art.jpg'
        },
        {
            'name': 'Elden Ring',
            'description': 'An action RPG developed by FromSoftware with worldbuilding by George R. R. Martin. It features a vast open world with challenging combat.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/b/b9/Elden_Ring_Box_art.jpg'
        },
        {
            'name': 'Horizon Zero Dawn',
            'description': 'An action RPG featuring a post-apocalyptic world dominated by robotic creatures. Players control Aloy, a hunter who seeks to uncover her past.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/9/93/Horizon_Zero_Dawn.jpg'
        },
        {
            'name': 'Ghost of Tsushima',
            'description': 'An action-adventure game set in feudal Japan during the Mongol invasion. Players control Jin Sakai, one of the last samurai on Tsushima Island.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/b/b6/Ghost_of_Tsushima.jpg'
        },
        {
            'name': 'Final Fantasy VII Remake',
            'description': 'A reimagining of the 1997 JRPG classic with modern graphics and a revised combat system.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/c/ce/FFVIIRemake.png'
        },
        {
            'name': 'Death Stranding',
            'description': 'An action game set in a post-apocalyptic United States. Players deliver supplies to isolated colonies and reconnect them via a wireless network.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/2/22/Death_Stranding.jpg'
        },
        {
            'name': 'Hades',
            'description': 'A roguelike action dungeon crawler where players control Zagreus, son of Hades, as he attempts to escape the Underworld.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/c/cc/Hades_cover_art.jpg'
        },
        {
            'name': 'Spider-Man: Miles Morales',
            'description': 'An action-adventure game featuring Miles Morales as the new Spider-Man, protecting New York City while Peter Parker is away.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/a/a3/Spider-Man_Miles_Morales.jpg'
        },
        {
            'name': 'Doom Eternal',
            'description': 'A first-person shooter where players battle demons from Hell as the Doom Slayer.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/9/9d/Cover_Art_of_Doom_Eternal.png'
        },
        {
            'name': 'Animal Crossing: New Horizons',
            'description': 'A life simulation game where players develop a deserted island into a thriving community of anthropomorphic animals.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/1/1f/Animal_Crossing_New_Horizons.jpg'
        }
    ]
    
    # Add 85 more games for a total of 100
    additional_games = [
        {
            'name': 'Assassin\'s Creed Valhalla',
            'description': 'Action RPG focusing on Viking raiders invading Anglo-Saxon England.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/f/f8/ACValhalla.jpg'
        },
        {
            'name': 'Sekiro: Shadows Die Twice',
            'description': 'Action-adventure game set in a fictional version of Sengoku period Japan.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/6/6e/Sekiro_art.jpg'
        },
        {
            'name': 'Control',
            'description': 'Supernatural third-person action-adventure with telekinetic abilities.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/2/21/Control_cover_art.jpg'
        },
        {
            'name': 'Resident Evil Village',
            'description': 'Survival horror game and the sequel to Resident Evil 7: Biohazard.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/2/2c/Resident_Evil_Village.png'
        },
        {
            'name': 'Hollow Knight',
            'description': 'Metroidvania-style action-adventure game with hand-drawn visuals.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/0/04/Hollow_Knight_first_cover_art.jpg'
        },
        {
            'name': 'Mass Effect Legendary Edition',
            'description': 'Remastered collection of the original Mass Effect trilogy.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/d/d4/Mass_Effect_Legendary_Edition_cover_art.jpeg'
        },
        {
            'name': 'Bloodborne',
            'description': 'Action RPG set in the Gothic Victorian-era inspired city of Yharnam.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/6/68/Bloodborne_Cover_Wallpaper.jpg'
        },
        {
            'name': 'Stardew Valley',
            'description': 'Farming simulation RPG where players manage inherited farmland.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/f/fd/Logo_of_Stardew_Valley.png'
        }
    ]
    sample_games.extend(additional_games)
    
    # Add more games with real images from Wikipedia and other sources
    more_games = [
        {
            'name': 'Fortnite',
            'description': 'A free-to-play battle royale game where 100 players fight to be the last person standing.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/commons/7/7c/Fortnite_F_lettermark_logo.png'
        },
        {
            'name': 'League of Legends',
            'description': 'A team-based strategy game where two teams of five champions battle to destroy the other\'s base.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/commons/2/2a/LoL_icon.svg'
        },
        {
            'name': 'Call of Duty: Warzone',
            'description': 'A free-to-play battle royale game based on the Call of Duty franchise.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/7/71/COD_Warzone_cover.jpg'
        },
        {
            'name': 'Valorant',
            'description': 'A free-to-play tactical first-person shooter developed by Riot Games.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/commons/f/fc/Valorant_logo_-_pink_color_version.svg'
        },
        {
            'name': 'FIFA 23',
            'description': 'A football simulation video game published by Electronic Arts.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/1/13/FIFA_23_Cover.jpg'
        },
        {
            'name': 'Apex Legends',
            'description': 'A free-to-play battle royale game where legendary competitors battle for glory and wealth.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/d/db/Apex_legends_cover.jpg'
        },
        {
            'name': 'Grand Theft Auto V',
            'description': 'An action-adventure game set in the fictional state of San Andreas, based on Southern California.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/a/a5/Grand_Theft_Auto_V.png'
        },
        {
            'name': 'Overwatch 2',
            'description': 'A team-based first-person shooter developed and published by Blizzard Entertainment.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/5/51/Overwatch_2_cover_art.jpg'
        },
        {
            'name': 'Dota 2',
            'description': 'A multiplayer online battle arena (MOBA) game developed by Valve.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/2/27/Dota_2_cover_art.jpg'
        },
        {
            'name': 'Rocket League',
            'description': 'A vehicular soccer video game developed by Psyonix.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/commons/e/e0/Rocket_League_coverart.jpg'
        },
        {
            'name': 'Among Us',
            'description': 'An online multiplayer social deduction game developed by InnerSloth.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/5/5f/Among_Us_Cover_Art.png'
        },
        {
            'name': 'Fall Guys',
            'description': 'A platform battle royale game developed by Mediatonic.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/5/5e/Fall_Guys_cover.jpg'
        },
        {
            'name': 'Rainbow Six Siege',
            'description': 'A tactical shooter game focusing on environmental destruction and team play.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/4/47/Tom_Clancy%27s_Rainbow_Six_Siege_cover_art.jpg'
        },
        {
            'name': 'Pokémon Legends: Arceus',
            'description': 'An action role-playing game set in the Pokémon universe.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/0/0f/Pok%C3%A9mon_Legends_Arceus_cover.jpg'
        },
        {
            'name': 'Destiny 2',
            'description': 'A free-to-play online-only multiplayer first-person shooter video game developed by Bungie.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/0/05/Destiny_2_%28artwork%29.jpg'
        },
        {
            'name': 'Genshin Impact',
            'description': 'An open-world action role-playing game developed by miHoYo.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/5/5d/Genshin_Impact_logo.svg'
        },
        {
            'name': 'World of Warcraft',
            'description': 'A massively multiplayer online role-playing game by Blizzard Entertainment.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/d/d0/World_of_Warcraft_Dragonflight_expansion_cover.jpg'
        },
        {
            'name': 'Counter-Strike: Global Offensive',
            'description': 'A multiplayer first-person shooter developed by Valve and Hidden Path Entertainment.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/6/6e/CSGOcoverMarch2020.jpg'
        },
        {
            'name': 'The Elder Scrolls V: Skyrim',
            'description': 'An open-world action role-playing game developed by Bethesda Game Studios.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/1/15/The_Elder_Scrolls_V_Skyrim_cover.png'
        },
        {
            'name': 'Fallout 4',
            'description': 'An open-world action role-playing game developed by Bethesda Game Studios.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/7/70/Fallout_4_cover_art.jpg'
        },
        {
            'name': 'Battlefield 2042',
            'description': 'A first-person shooter game developed by DICE and published by Electronic Arts.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/e/ec/Battlefield_2042_cover_art.jpg'
        },
        {
            'name': 'Sea of Thieves',
            'description': 'An action-adventure game developed by Rare in which players explore an open world via a pirate ship.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/7/77/Sea_of_thieves_cover_art.jpg'
        },
        {
            'name': 'Terraria',
            'description': 'An action-adventure sandbox game developed by Re-Logic.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/2/20/Terraria_Steam_artwork.jpg'
        },
        {
            'name': 'Persona 5',
            'description': 'A role-playing game developed by Atlus.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/b/b0/Persona_5_cover_art.jpg'
        },
        {
            'name': 'Marvel\'s Guardians of the Galaxy',
            'description': 'An action-adventure game developed by Eidos-Montréal based on Marvel\'s Guardians of the Galaxy.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/a/a8/Guardians_of_the_Galaxy_%28video_game%29.jpg'
        },
        {
            'name': 'It Takes Two',
            'description': 'A cooperative action-adventure platform game developed by Hazelight Studios.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/a/a2/It_Takes_Two_cover_art.jpg'
        },
        {
            'name': 'Diablo IV',
            'description': 'An action role-playing game developed and published by Blizzard Entertainment.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/a/a6/Diablo_IV_cover_art.jpg'
        },
        {
            'name': 'Monster Hunter Rise',
            'description': 'An action role-playing game developed and published by Capcom.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/9/95/Monster_Hunter_Rise_Box_art.jpg'
        },
        {
            'name': 'Dying Light 2',
            'description': 'An open-world action role-playing game developed by Techland.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/6/6c/DyingLight2.jpg'
        },
        {
            'name': 'Far Cry 6',
            'description': 'A first-person shooter game developed by Ubisoft Toronto and published by Ubisoft.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/3/35/Far_cry_6_cover.jpg'
        },
        {
            'name': 'Forza Horizon 5',
            'description': 'A racing video game set in an open world environment based in a fictional representation of Mexico.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/8/86/Forza_Horizon_5_cover_art.jpg'
        },
        {
            'name': 'Microsoft Flight Simulator',
            'description': 'A flight simulator developed by Asobo Studio and published by Microsoft.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/3/34/Microsoft_Flight_Simulator_%282020_video_game%29.jpg'
        },
        {
            'name': 'Psychonauts 2',
            'description': 'A platform game developed by Double Fine and published by Xbox Game Studios.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/7/73/Psychonauts_2_cover_art.jpg'
        },
        {
            'name': 'Deathloop',
            'description': 'A first-person shooter developed by Arkane Studios and published by Bethesda Softworks.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/5/52/Deathloop_cover_art.jpg'
        },
        {
            'name': 'Kena: Bridge of Spirits',
            'description': 'An action-adventure game developed and published by Ember Lab.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/e/e5/Kena_Bridge_of_Spirits_cover_art.jpg'
        },
        {
            'name': 'Returnal',
            'description': 'A third-person shooter psychological horror video game with roguelike elements.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/0/0a/Returnal_cover_art.jpg'
        },
        {
            'name': 'Metroid Dread',
            'description': 'An action-adventure game developed by MercurySteam and Nintendo EPD.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/4/44/Metroid_Dread_cover_art.jpg'
        },
        {
            'name': 'Hitman 3',
            'description': 'A stealth game developed and published by IO Interactive.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/4/4b/Hitman_3_Packart.jpg'
        },
        {
            'name': 'Little Nightmares II',
            'description': 'A puzzle-platformer horror adventure game developed by Tarsier Studios.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/8/8a/Little_Nightmares_II_cover_art.jpg'
        },
        {
            'name': 'Back 4 Blood',
            'description': 'A first-person shooter developed by Turtle Rock Studios and published by Warner Bros. Interactive Entertainment.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/3/32/Back_4_Blood_cover_art.jpg'
        },
        {
            'name': 'Age of Empires IV',
            'description': 'A real-time strategy video game developed by Relic Entertainment and published by Xbox Game Studios.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/a/ab/Age_of_Empires_IV_cover_art.jpg'
        },
        {
            'name': 'Star Wars Jedi: Fallen Order',
            'description': 'An action-adventure game set in the Star Wars universe following a Jedi Padawan.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/1/13/Cover_art_of_Star_Wars_Jedi_Fallen_Order.jpg'
        },
        {
            'name': 'Tales of Arise',
            'description': 'A Japanese action role-playing game developed by Bandai Namco Studios.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/0/04/Tales_of_Arise_cover_art.jpg'
        },
        {
            'name': 'Borderlands 3',
            'description': 'An action role-playing first-person shooter video game developed by Gearbox Software.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/2/20/Borderlands_3_cover_art.jpg'
        },
        {
            'name': 'Ratchet & Clank: Rift Apart',
            'description': 'A third-person shooter platform game developed by Insomniac Games.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/7/7c/Ratchet_%26_Clank_Rift_Apart_cover_art.jpg'
        },
        {
            'name': 'Disco Elysium',
            'description': 'A non-traditional role-playing game featuring a detective with a unique skill system.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/2/2c/Disco_Elysium_Cover_art.jpg'
        },
        {
            'name': 'Halo Infinite',
            'description': 'A first-person shooter game developed by 343 Industries and published by Xbox Game Studios.',
            'image_url': 'https://upload.wikimedia.org/wikipedia/en/d/d1/Halo_Infinite_cover_art.png'
        }
    ]
    
    sample_games.extend(more_games)
    
    # Add all games to database
    for game_data in sample_games:
        game = Game(**game_data)
        db.session.add(game)
    
    db.session.commit()
    flash(f'Sample data added successfully! {len(sample_games)} games are now available.', 'success')
    return redirect(url_for('games'))

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('error.html', error_code=404, error_message='Page not found'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('error.html', error_code=500, error_message='Internal server error'), 500
