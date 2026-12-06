from fastapi import FastAPI,Request,status,Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException 
from schemas import PostCreate,PostResponse,PostUpdate,UserCreate,UserResponse,UserUpdate
from fastapi import HTTPException

from database import engine,Base,get_db
import models
from sqlalchemy import select
from sqlalchemy.orm import Session
from typing import Annotated


Base.metadata.create_all(bind=engine)

app=FastAPI()

templates=Jinja2Templates(directory="templates")

app.mount("/static",StaticFiles(directory="static"),name="static")
app.mount("/media",StaticFiles(directory="media"),name="media")


@app.get("/",name="home",include_in_schema=False)
@app.get("/posts",name="posts",include_in_schema=False)
def home(request:Request,db:Annotated[Session,Depends(get_db)]):
    result=db.execute(select(models.Post))
    posts=result.scalars().all()

    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={
            "posts":posts
        }
    )


@app.get("/posts/{post_id}",include_in_schema=False)
def post_page(post_id:int,request:Request,db:Annotated[Session,Depends(get_db)]):
    result=db.execute(select(models.Post).where(models.Post.id==post_id))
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
def user_posts_page(request:Request,user_id:int,db:Annotated[Session,Depends(get_db)]):
    result=db.execute(select(models.User).where(models.User.id==user_id))
    user=result.scalars().first()
    if not user:
        raise HTTPException(
            status=status.HTTP_404_NOT_FOUND,
            detail="User Not Found!!"
        )
    result=db.execute(select(models.Post).where(models.Post.user_id==user_id))
    posts=result.scalars().all()
    # return posts
    return templates.TemplateResponse(
        request=request,
        name="user_posts.html",
        context={"posts":list(posts),
                    "user":user,
                    "title":f"{user.username}'s posts"
                }
            )

@app.post("/api/users",response_model=UserResponse)
def create_user(user:UserCreate,db:Annotated[Session,Depends(get_db)]):
    result=db.execute(select(models.User).where(models.User.username==user.username))
    existing_user=result.scalars().first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already exists"
        )
    result=db.execute(select(models.User).where(models.User.email==user.email))
    existing_email=result.scalars().first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already exists"
        )
    new_user=models.User(username=user.username,email=user.email)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user

@app.get("/api/users/{user_id}",response_model=UserResponse)
def get_user(user_id:int,db:Annotated[Session,Depends(get_db)]):

    result=db.execute(select(models.User).where(models.User.id==user_id))
    user=result.scalars().first()

    if user:
        return user
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="User not found"
    )
@app.get("/api/users/{user_id}/posts",response_model=list[PostResponse])
def get_user_posts(user_id:int,db:Annotated[Session,Depends(get_db)]):
    result=db.execute(select(models.User).where(models.User.id==user_id))
    user=result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User Not Found"
        )
    result=db.execute(select(models.Post).where(models.Post.user_id==user_id))
    posts=result.scalars().all()
    return posts

@app.patch("/api/users/{user_id}",response_model=UserResponse)
def update_user(user_id:int,user_update:UserUpdate,db:Annotated[Session,Depends(get_db)]):
    result=db.execute(select(models.User).where(models.User.id==user_id))
    user=result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User Not Found!!!"
        )

    if user_update.username is not None and user_update.username!=user.username:
        result=db.execute(select(models.User).where(models.User.username==user_update.username))

        existing_user=result.scalars().first()
        if  existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already exists!!!"
            )
    if user_update.email is not None and user_update.email!=user.email:
        result=db.execute(select(models.User).where(models.User.email==user.email))
        
        existing_email=result.scalars().first()
        if  existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already exists!!!"
            )

    if user_update.username is not None:
        user.username=user_update.username
    if user_update.email is not None:
        user.email=user_update.username
    if user_update.image_file is not None:
        user.image_file=user_update.image_file

    db.commit()
    db.refresh(user)
    return user

@app.delete("/api/users/{user_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id:int,db:Annotated[Session,Depends(get_db)]):
    result=db.execute(select(models.User).where(models.User.id==user_id))
    user=result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User Not Found!!!"
        )
    db.delete(user)
    db.commit()
    

@app.get("/api/posts",response_model=list[PostResponse])
def api_posts(request: Request,db:Annotated[Session,Depends(get_db)]):
    result=db.execute(select(models.Post))
    posts=result.scalars().all()
    return posts


@app.post("/api/posts",response_model=PostResponse,status_code=status.HTTP_201_CREATED)
def create_post(post:PostCreate,db:Annotated[Session,Depends(get_db)]):
    result=db.execute(select(models.User).where(models.User.id==post.user_id))
    user=result.scalars().first()
    if not user:
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not Found!!"
        )
    new_post=models.Post(
        title=post.title,
        content=post.content,
        user_id=post.user_id
    )

    db.add(new_post)
    db.commit()
    db.refresh(new_post)
    return new_post

@app.get("/api/posts/{post_id}",response_model=PostResponse)
def get_post(post_id:int,db:Annotated[Session,Depends(get_db)]):
    result=db.execute(select(models.Post).where(models.Post.id==post_id))
    post=result.scalars().first()
    if post:
        return post
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Post Not Found"
    )

@app.put("/api/posts/{post_id}",response_model=PostResponse)
def update_post_full(post_id:int,post_data:PostCreate,db:Annotated[Session,Depends(get_db)]):
    result=db.execute(select(models.Post).where(models.Post.id==post_id))
    post=result.scalars().first()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post Not Found!!!"
        )
    if post_data.user_id!=post.user_id:
        result=db.execute(select(models.User).where(models.User.id==post_data.user_id))
        user=result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not Found!!"
            )
    post.title=post_data.title
    post.content=post_data.content
    post.user_id=post_data.user_id
    db.commit()
    db.refresh(post)
    return post

@app.patch("/api/posts/{post_id}",response_model=PostResponse)
def update_post_partial(post_id:int,post_data:PostUpdate,db:Annotated[Session,Depends(get_db)]):
    result=db.execute(select(models.Post).where(models.Post.id==post_id))
    post=result.scalars().first()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post Not Found!!!"
        )
    update_data=post_data.model_dump(exclude_unset=True)
    for feild,value in update_data.items():
        setattr(post,feild,value)
    db.commit()
    db.refresh(post)
    return post

@app.delete("/api/posts/{post_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_post(post_id:int,db:Annotated[Session,Depends(get_db)]):
    result=db.execute(select(models.Post).where(models.Post.id==post_id))
    post=result.scalars().first()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post Not Found!!!"
        )
    db.delete(post)
    db.commit()
    

@app.exception_handler(StarletteHTTPException)
def general_exception_handler(request:Request,exception:StarletteHTTPException):
    message=(exception.detail if exception.detail else "PLease try AGian")
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=exception.status_code,
           content= {"detail":message}
        )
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
def validation_exception_handler(request:Request,exception:RequestValidationError):
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={
                "detail":exception.errors()
            }
        )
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