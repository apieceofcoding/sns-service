package com.apiece.springboot_sns_sample.controller;

import com.apiece.springboot_sns_sample.api.post.PostResponse;
import com.apiece.springboot_sns_sample.config.auth.AuthUser;
import com.apiece.springboot_sns_sample.controller.dto.RecommendResponse;
import com.apiece.springboot_sns_sample.domain.post.PostService;
import com.apiece.springboot_sns_sample.domain.recommend.RecommendFeedService;
import com.apiece.springboot_sns_sample.domain.user.User;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequiredArgsConstructor
public class RecommendController {

    private final RecommendFeedService recommendFeedService;
    private final PostService postService;

    @GetMapping("/api/v1/recommend")
    public RecommendResponse get(@AuthUser User user) {
        if (user == null) throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        var posts = postService.enrichWithUserContext(recommendFeedService.get(user.getId()), user);
        return new RecommendResponse(posts.stream().map(PostResponse::from).toList(), null, false);
    }
}
