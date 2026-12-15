package com.apiece.springboot_sns_sample.api;

import com.apiece.springboot_sns_sample.config.auth.AuthUser;
import com.apiece.springboot_sns_sample.domain.postaction.PostActionService;
import com.apiece.springboot_sns_sample.domain.postaction.PostActionType;
import com.apiece.springboot_sns_sample.domain.user.User;
import org.junit.jupiter.api.Test;
import org.springframework.core.MethodParameter;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.bind.support.WebDataBinderFactory;
import org.springframework.web.context.request.NativeWebRequest;
import org.springframework.web.method.support.HandlerMethodArgumentResolver;
import org.springframework.web.method.support.ModelAndViewContainer;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class PostActionControllerTest {
    private final PostActionService postActionService = mock(PostActionService.class);

    private MockMvc mvc() {
        User user = User.create("reader", "");
        ReflectionTestUtils.setField(user, "id", 7L);
        return MockMvcBuilders.standaloneSetup(new PostActionController(postActionService))
            .setCustomArgumentResolvers(new HandlerMethodArgumentResolver() {
                public boolean supportsParameter(MethodParameter parameter) {
                    return parameter.hasParameterAnnotation(AuthUser.class);
                }
                public Object resolveArgument(MethodParameter parameter, ModelAndViewContainer container,
                        NativeWebRequest request, WebDataBinderFactory factory) { return user; }
            }).build();
    }

    @Test
    void usesLoggedInUser() throws Exception {
        mvc().perform(post("/api/v1/post_actions?userId=999").contentType("application/json")
            .content("{\"action\":\"CLICK\",\"postId\":4,\"userId\":999}"))
            .andExpect(status().isNoContent());
        verify(postActionService).record(7L, 4L, PostActionType.CLICK);
    }

    @Test
    void rejectsOtherActions() throws Exception {
        var mvc = mvc();
        for (String body : new String[] {
            "{\"action\":\"LIKE\",\"postId\":4}",
            "{\"action\":\"click\",\"postId\":4}"
        }) mvc.perform(post("/api/v1/post_actions").contentType("application/json").content(body))
                .andExpect(status().isBadRequest());
        verifyNoInteractions(postActionService);
    }
}
