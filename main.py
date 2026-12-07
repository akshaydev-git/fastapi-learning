from contextlib import asynccontextmanager
from fastapi.exception_handlers import http_exception_handler,request_validation_exception_handler

from fastapi import FastAPI,Request,status,Depends
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException 

from fastapi import HTTPException

from database import engine,Base,get_db
import models
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from typing import Annotated

from routers import users,posts


@asynccontextmanager
async def lifespan(_app:FastAPI):
    #startup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

    #shutdown
    await engine.dispose()

app=FastAPI(lifespan=lifespan)



templates=Jinja2Templates(directory="templates")

app.mount("/static",StaticFiles(directory="static"),name="static")
app.mount("/media",StaticFiles(directory="media"),name="media")

app.include_router(users.router,prefix="/api/users",tags=["users"])
app.include_router(posts.router,prefix="/api/posts",tags=["posts"])

@app.get("/",name="home",include_in_schema=False)
@app.get("/posts",name="posts",include_in_schema=False)
async def home(request:Request,db:Annotated[AsyncSession,Depends(get_db)]):
    result= await db.execute(
        select(models.Post)
        .options(selectinload(models.Post.author))
        )
    posts=result.scalars().all()

    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={
            "posts":posts
        }
    )


@app.get("/posts/{post_id}",include_in_schema=False)
async def post_page(post_id:int,request:Request,db:Annotated[AsyncSession,Depends(get_db)]):
    result=await db.execute(
        select(models.Post)
        .options(selectinload(models.Post.author))
        .where(models.Post.id==post_id)
        )
    post=result.scalars().first()
    if post:
        title=post.title[:50]
        return templates.TemplateResponse(
                        request=request,
                        name="post.html",
                        context={
                            "post":post
                        }
                    )
            
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Requested post with{post_id} , Not Found!!!"
    )

@app.get("/users/{user_id}/posts",name="user_posts_page",include_in_schema=False)
async def user_posts_page(request:Request,user_id:int,db:Annotated[AsyncSession,Depends(get_db)]):
    result=await db.execute(select(models.User).where(models.User.id==user_id))
    user=result.scalars().first()
    if not user:
        raise HTTPException(
            status=status.HTTP_404_NOT_FOUND,
            detail="User Not Found!!"
        )
    result=await db.execute(
        select(models.Post)
        .options(selectinload(models.Post.author))
        .where(models.Post.user_id==user_id)
        )
    posts=result.scalars().all()
    # return posts
    return templates.TemplateResponse(
        request=request,
        name="user_posts.html",
        context={"posts":posts,
                    "user":user,
                    "title":f"{user.username}'s posts"
                }
            )



    

@app.exception_handler(StarletteHTTPException)
async def general_exception_handler(request:Request,exception:StarletteHTTPException):
    if request.url.path.startswith("/api"):
        return await http_exception_handler(request,exception)
    
    message=(exception.detail if exception.detail else "PLease try AGian")
    return templates.TemplateResponse(
        request=request,
        name="error.html",
        context={
            "status_code":exception.status_code,
            "title":exception.status_code,
            "detail":message
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request:Request,exception:RequestValidationError):
    if request.url.path.startswith("/api"):
        return await request_validation_exception_handler(request,exception)
    return templates.TemplateResponse(
        request=request,
        name="error.html",
        context={
            "status_code":status.HTTP_422_UNPROCESSABLE_CONTENT,
            "title":status.HTTP_422_UNPROCESSABLE_CONTENT,
            "detail":"Inavlid Request.Please check your input and try again!!"
        },
         status_code=status.HTTP_422_UNPROCESSABLE_CONTENT
      )