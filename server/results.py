import json 

from server.models import Game, GamePlayer


def save_game_result(db, game_id, game, user_ids):
    if not game.finished:
        return False
    
    db_game = db.get(Game, game_id)
    if db_game is None:
        return False
    
    db_game.status = "finished"
    if game.winner is not None:
        index = game.players.index(game.winner)
        db_game.id_users_winner = user_ids[index]
        
    old = db.query(GamePlayer).filter(GamePlayer.id_games == game_id).all()
    for row in old:
        db.delete(row)
    db.commit()
    
    for i in range(len(game.players)):
        player = game.players[i]
        
        hand = []
        for card in player.hand:
            hand.append(card.to_dict())
            
        row = GamePlayer(id_games=game_id, id_users=user_ids[i], seat=i,
                         hand=json.dumps(hand, ensure_ascii=False),
                         score=player.hand_points())
        db.add(row)
        
    db.commit()
    return True
