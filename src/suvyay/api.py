from fastapi import FastAPI

from suvyay.modules.auth.controller import router as authRouter
from suvyay.modules.ai.controller import router as aiRouter
from suvyay.modules.transactions.controller import router as transactionRouter
from suvyay.modules.people.controller import router as peopleRouter
from suvyay.modules.borrow_lends.controller import router as borrowLendsRouter
from suvyay.modules.ledgers.controller import router as ledgerRouter


def register_routers(app: FastAPI):
    app.include_router(authRouter)
    app.include_router(aiRouter)
    app.include_router(transactionRouter)
    app.include_router(peopleRouter)
    app.include_router(borrowLendsRouter)
    app.include_router(ledgerRouter)


