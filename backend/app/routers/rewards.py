"""EcoCoin: әмиян, сыйлықтар дүкені және күнделікті сұрыптау ойыны."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models import User
from app.schemas import (GameResult, GameRoundOut, GameSubmit, RedeemOut, RewardCreate,
                         RewardOut, RewardUpdate, WalletOut)
from app.services import coin_service

router = APIRouter(tags=["EcoCoin"])


@router.get("/api/wallet", response_model=WalletOut)
def my_wallet(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Баланс, соңғы операциялар, промокодтар және монета табу ережелері."""
    return coin_service.wallet(db, user)


@router.get("/api/rewards", response_model=list[RewardOut])
def list_rewards(db: Session = Depends(get_db)):
    return coin_service.list_rewards(db)


@router.post("/api/rewards", response_model=RewardOut, status_code=201,
             dependencies=[Depends(require_admin)])
def create_reward(data: RewardCreate, db: Session = Depends(get_db)):
    return coin_service.create_reward(db, data)


@router.patch("/api/rewards/{reward_id}", response_model=RewardOut,
              dependencies=[Depends(require_admin)])
def update_reward(reward_id: int, data: RewardUpdate, db: Session = Depends(get_db)):
    return coin_service.update_reward(db, reward_id, data)


@router.post("/api/rewards/{reward_id}/redeem", response_model=RedeemOut, status_code=201)
def redeem_reward(reward_id: int, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    """EcoCoin-ды сыйлыққа айырбастау -> бірегей промокод."""
    return coin_service.redeem(db, reward_id, user)


@router.post("/api/game/start", response_model=GameRoundOut)
def start_game(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Бүгінгі раунд (күніне бір рет). Дұрыс жауаптар клиентке жіберілмейді."""
    return coin_service.start_game(db, user)


@router.post("/api/game/submit", response_model=GameResult)
def submit_game(data: GameSubmit, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    """Жауаптарды сервер тексереді: әр дұрыс жауап = 2 EcoCoin."""
    return coin_service.submit_game(db, user, data.answers)
